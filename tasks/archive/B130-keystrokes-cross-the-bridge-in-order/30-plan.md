# B130 — plan

Line numbers are at b29e8dd. frb is 2.13.0 on both sides
(`core/Cargo.lock`, `mobile/packages/keepclone_core/pubspec.yaml`);
its crate sources are under `~/.cargo/registry/src/*/flutter_rust_bridge-2.13.0`
(`FRB-RS` below) and `threadpool-1.8.1` (`TP`), the pub package under
`~/.pub-cache/hosted/pub.dev/flutter_rust_bridge-2.13.0` (`FRB-DART`).

## Analysis

### Layer 1 — Dart to frb: ordered (proof)

Every step from the editor to the job entering frb's pool queue is a
plain synchronous call on the isolate's thread, made before the
generated `Future` is returned. Dart runs an `async` function
synchronously up to its first `await`, and the only `await`s on this
path come after the call.

```yaml
open_note_editor.dart:425-428    one body change: its operations, then
                                 _holdCaret, in one Dart turn
open_note_editor.dart:529-545    _sendEdit: unawaited(_core.edit(...))
core_editor.dart:47-57, core_client.dart:80-98
                                 edit -> reading -> answerTo: `send`
                                 is called before the first await
open_note_editor.dart:1586-1593  _MineToo.send: synchronous
bridge_core_client.dart:66-72    send: mints the id, calls dispatch
core_bindings.dart:65-69         GeneratedCoreBindings.dispatch
packages/keepclone_core/lib/src/rust/api.dart:52-56
packages/keepclone_core/lib/src/rust/frb_generated.dart:566-592
                                 crateApiDispatch -> handler.executeNormal
FRB-DART lib/src/main_components/handler.dart:13-18
                                 executeNormal: a port, task.callFfi(port)
                                 synchronously, then returns the future
FRB-DART lib/src/codec/pde.dart:6-22
                                 pdeCallFfi -> pdeFfiDispatcherPrimary
FRB-DART lib/src/generalized_frb_rust_binding/_io.dart:47-61,
FRB-DART lib/src/ffigen_generated/multi_package.dart:252-284
                                 a dart:ffi call of the C symbol
FRB-RS src/internal_generated/mod.rs:8-16
                                 extern "C" frb_pde_ffi_dispatcher_primary
core/bindings/flutter/src/frb_generated.rs:4100-4120
                                 func 12 -> wire__crate__api__dispatch_impl
frb_generated.rs:270-285         wrap_normal; the decode of the Command
                                 (277-280) runs here, on the Dart thread
FRB-RS src/handler/implementation/handler.rs:63-82, 151-183
                                 wrap_normal_or_async: prepare() then
                                 execute(), both on the calling thread
FRB-RS src/handler/implementation/executor.rs:52-83
                                 execute_normal -> thread_pool.execute(job)
FRB-RS src/thread_pool/io.rs:7-17
                                 SimpleThreadPool(threadpool::ThreadPool)
TP src/lib.rs:427-435            execute: jobs.send(Box::new(job))
```

So jobs enter the pool's queue in program order.

### Layer 2 — frb's pool: not ordered (counter-example)

```yaml
frb_generated.rs:52              frb_generated_default_handler!()
FRB-RS src/for_generated/boilerplate.rs:209-224
                                 DefaultHandler<SimpleThreadPool>::
                                 new_simple(Default::default())
FRB-RS src/thread_pool/io.rs:7   #[derive(Default)] -> threadpool's
TP src/lib.rs:687-691            Default = ThreadPool::new(num_cpus::get())
TP src/lib.rs:750-769            worker loop: lock job_receiver, recv,
                                 drop the lock ("Only lock jobs for the
                                 time it takes to get a job, not run it",
                                 751-752), then job.call_box()
```

Dequeue is FIFO, but the lock is released before the job runs, so on
any machine with more than one core job k and job k+1 run at once on
two workers (the S23 has eight). What each body does before it posts:

```yaml
executor.rs:66-74                 catch_unwind, Rust2DartSender::new,
                                  TaskContext::new, task(...)
frb_generated.rs:281-283          transform_result_sse -> api::dispatch
api.rs:72-77 -> actor.rs:150-158
                                  actor_slot(): the ACTOR std Mutex (not
                                  fair), clone, guard dropped
actor.rs:82-93                    mpsc::channel(), Box::new(command)
actor.rs:113-117                  commands.send(envelope)  <- the post
```

Counter-example schedule: worker A dequeues job k; worker B dequeues
job k+1; A is pre-empted anywhere before `actor.rs:115`; B runs to its
`send`. The actor receives k+1 first. Nothing in the bindings or in frb
excludes it.

### Layer 3 — the actor's mailbox: faithful to layer 2

`std::sync::mpsc` delivers sends in the order they happened; the actor
serves one envelope at a time (`actor.rs:220-249`). It applies exactly
the order layer 2 produced. Each reply goes back on its call's own
port (`executor.rs:71, 76`), sent from whichever worker ran it, so the
replies are unordered too — `_answeredCaret`'s "last answer read is the
newest operation's" (`open_note_editor.dart:142-149`) has the same hole.

### Why it matters on every keystroke

Every `Edit` of one Dart turn names the same `view`
(`open_note_editor.dart:534`); the core rebases only against what
landed since that view (`core/crates/keepclone-core/src/application/
editor.rs:142-167`), so it cannot tell a swapped pair from an intended
one. A body change sends at least two commands back to back — its
operations and a `HoldCaret` (425-428) — onto idle workers, which is
the likeliest schedule for a swap. Consequences: a character misplaced
(and drawn back by the next reconcile), or the caret anchor taken one
keystroke early. `U009`/`F113` saw none on a device; that narrows the
window, it does not close it.

### Verdict

```yaml
layer 1 Dart -> frb queue:    ordered, proven
layer 2 pool -> actor post:   NOT ordered, counter-example above
layer 3 mailbox -> actor:     faithful to layer 2
end to end:                   not guaranteed; replies not ordered either
```

The web shell has no such problem: its worker serves a `VecDeque` in
`onmessage` order (`doc/design-notes/2026-09-20-the-same-slice-
through-a-worker.md:239-241, 259-260`).

## Implementation Strategy

**`BridgeCoreClient` sends one command at a time.** `send` still mints
the id and returns `Sent` at once; the command is handed to
`CoreBindings.dispatch` only once the previous command's reply has
completed, with a value or an error. Dart's isolate is single-threaded,
so command k's reply completing — which happens after its body posted
and was served — happens-before command k+1's `dispatch`; the three
layers then carry one command at a time and order is by construction.
Replies complete in send order for the same reason.

Nothing on the typing path waits: the field is optimistic and the
editor still never awaits between keystrokes (T024/F113). What is lost
is the overlap of one frb hop and one isolate turn per command; the
actor served one command at a time already, so a command behind a long
one (a `SyncPass`) waits as long as it did in the mailbox.

### Veto table

| | (c) shell queue — **chosen** | (d) one-worker frb handler | (a) `#[frb(sync)]` post + async answer | (b) actor re-sequences by `command_id` |
|---|---|---|---|---|
| Message change | no | no | no | no, but `command_id` becomes a gapless sequence |
| Core / binding change | none | hand-written `static FLUTTER_RUST_BRIDGE_HANDLER` (detected by codegen, `flutter_rust_bridge_codegen-2.13.0/src/library/codegen/parser/hir/flat/parser/existing_handler.rs:34`), a `threadpool` dependency, `frb_generated.rs` regenerated — the serial merge point | `api.rs` splits `dispatch` in two, both halves regenerated | `actor.rs` buffers out-of-order envelopes |
| UI thread can block | no | no | **yes**: the post takes the `ACTOR` mutex, held across the database open in `start` and the re-subscribe round trip (`actor.rs:134-147`, T052) — U008's veto (`doc/design-notes/2026-09-20-working-over-the-bridge.md:283-290, 416-420`) | no |
| API shaped around frb | no: the shell's glue in front of the bindings (ADR-0038 r4) | binding-local, API unchanged | **yes**: two calls where the web has one message | binding-local |
| Test that fails when removed, no library | **yes**, deterministic, in `fvm flutter test` | no: only over the library, and a race test is probabilistic | over the library | over the library |
| Failure mode | a command waits on a reply that never comes — as it waits in the mailbox today; **and a command queued behind one in flight lives as long as the isolate, not the process**: on Android 11 and below, back at the root finishes the activity while the process and actor run on, so with a `SyncPass` in flight a pin made from the list, `Background` and `GoingAway` (`sync_running.dart:103-130`) never reach the core (at b29e8dd they were pool jobs, applied after the pass). The editor's edits are safe: its leave awaits `CloseNote`'s answer. Nothing inside (c) removes it | same first half; **keeps the process lifetime** (a job in the pool outlives the isolate), and would also serialise `start()` against the first `dispatch` | UI jank on contention | **one lost id wedges every later command** (a dispatch that throws before the FFI call, a hot restart restarting at 1, a second client) |
| Pipelining | lost (one hop + one isolate turn per command) | half kept (next body starts when the worker frees) | kept | kept |
| Verdict | **take it** | runner-up, if the maintainer wants the guarantee inside the binding as the web has it | vetoed | vetoed |

A shell queue that sends the next command when the previous one was
*posted* rather than answered needs (a) to know "posted", and falls
with it.

### If the maintainer picks (d) instead

Files change to `core/bindings/flutter/{Cargo.toml, src/lib.rs or a
new src/handler.rs, src/frb_generated.rs}` plus the five-file
regeneration hash gate (`bindings.md`, "What is committed"); the unit
test becomes a host-library test only; the trap on `bindings.md` names
the handler instead of the client. Everything else in this plan holds.
The executor does not choose between (c) and (d).

## Files to Modify

```yaml
mobile/lib/core/bridge_core_client.dart:
  send hands a command to the bindings once the previous has answered;
  the doc comment says why (frb's pool) and points at the trap
mobile/lib/core/core_client.dart:
  CoreClient.send's contract: commands are served and answered in the
  order they were sent (FakeCoreClient already honours it; confirm,
  do not change)
mobile/test/core/core_client_test.dart:
  the ordering tests (Test claims below); the first test's
  `commandIds deepEquals [1, 2]` (18-28) pins today's pipelining and
  changes to what the new contract says — intended
mobile/tool/measure/core_bridge_test.dart (and support/measure.dart):
  the burst probe and its timing, inside the enrolled slice (enrolment
  needs a server: the frb library has no fake one,
  core/crates/keepclone-core/tests/golden_path.rs:126-150)
core/doc/architecture/bindings.md:
  a trap: two frb `dispatch` calls are not ordered; the three layers
  with the frb file:line; binds actor.rs and bridge_core_client.dart;
  names the client as what orders them
mobile/doc/architecture/editor.md:
  57-61 the SD's "(not awaited, but ordered)" says by whom;
  398-406 the B120 entry: a read sent after an attach is ordered after
  it; the wait on pictures in flight stays and says why it still does;
  893 checked
mobile/doc/architecture/notes-list.md:
  693-709 F149's trap: the reasoning, not the behaviour — the client
  orders AddLabel before OpenNote; the await and its test stay
mobile/lib/notes/editor/open_note_editor.dart:
  comments only — 142-149, 313-314, 525-528 name the client's order
doc/toolbox.md:
  the tool/measure row says the slice now includes the burst
```

## Task Checklist

1. Baseline at the branch point: the mobile gate green; the release
   library and second-device binary build; `tool/measure` green
   against the stack.
2. Write the burst probe first and run it against today's client;
   record in the log whether it reordered and how often. A pass here
   does not refute the analysis, and is recorded as such.
3. Take the burst timing on today's client.
4. Write the unit tests; they fail against today's client.
5. Make `BridgeCoreClient` order its dispatches; adjust the first
   existing test.
6. Probe and timing again; unit tests green.
7. The trap on `bindings.md`; the contract on `core_client.dart`; the
   editor, notes-list and comment wording; the toolbox row.
8. The done gate.
9. S23 smoke: fast typing, an autocorrect replacement, a paste, returns
   in a checklist — no lag felt, nothing misplaced. Not a gate for the
   proof: a reorder that is not seen on a device proves nothing.

### Test claims

```yaml
unit (fvm flutter test, fake CoreBindings):
  - a second command is not handed to the bindings until the first
    has answered, and then is
  - ids are minted at send, in send order, and Sent answers at once
  - a first command that throws, or is refused, does not hold up the
    second
  - replies complete in send order
  each fails when the ordering in BridgeCoreClient is removed
host, real library (tool/measure):
  - at least 1000 edits sent unawaited, each counted as if the previous
    had landed, read back as the text they spell
  - the burst's first-send-to-last-answer time, release build, before
    and after, printed with the build it measured
```

## Boundaries

- **`api.rs`, `actor.rs`, `frb_generated.rs` and
  `mobile/packages/keepclone_core/` are untouched.** `api.rs`'s doc
  comments are copied into the generated Dart, so even a comment there
  is a regeneration and the serial merge point (`bindings.md`).
- **No message change and no `core/crates` change.**
- **`CoreClient` keeps its two members and `Sent` its shape**; `send`
  stays synchronous and answers the id before the reply — the echo
  contract (`core_client.dart:26-38`, `bridge_core_client.dart:5-10`).
- **F149's `_writeANewNote` await on `AddLabel`, and B120's wait on
  `_picturesInFlight` in `_holdsNoPicture`, stay**, with their tests.
  Only the prose explaining them changes.
- **`test/support/fake_core_client.dart` is not given a queue**; it
  answers in order already.
- **No timeout, retry or respawn in the queue.** A core that never
  answers is `B047`'s and `T052`'s.
- `B131` and `B132` are not touched; `frontend/` is read-only.

## Definition of done

```sh
cd mobile && fvm dart format .           # git diff shows no format-only change
cd mobile && fvm flutter analyze         # No issues found
cd mobile && fvm flutter test            # all green
cd core && cargo build --release -p keepclone-flutter
cd core && cargo build --release -p keepclone-flutter --examples
cd mobile && KEEPCLONE_CORE_LIB=../core/target/release/libkeepclone_flutter.so \
  fvm flutter test tool/measure          # all green, burst printed
cairn arch check                         # clean
cairn context mobile/lib/core/bridge_core_client.dart   # lists the new trap
git diff --stat b29e8dd -- core/crates core/bindings mobile/packages   # empty
grep -n "the bridge does not order two dispatches" mobile/lib/notes/editor/open_note_editor.dart   # nothing
grep -n "puts the command on the bridge synchronously" mobile/lib/notes/editor/open_note_editor.dart   # nothing
grep -n "not ordered at all" mobile/doc/architecture/notes-list.md   # nothing
grep -n "Only an awaited answer" mobile/doc/architecture/editor.md   # nothing
```

`tool/measure` needs the machine-wide stack (`docker compose up`) and
the second-device binary (`doc/toolbox.md`).

## Risks

- **A command answered only after something the shell sends later**
  would deadlock the queue. None exists: the core calls out only to
  the secure store, and `secure_store_adapter.dart` sends no command.
  The trap states the rule; shown by the full `tool/measure` slice
  running green.
- **An isolate turn per command.** A frame in progress delays the next
  send; the burst timing states the cost, and the S23 smoke shows
  whether it is felt.
- **Head of line behind a `SyncPass`.** Commands wait in Dart instead
  of the mailbox, for the same time; shown by the slice's pass step.
- **A synchronous throw from the generated call** (`RustLib` not
  initialised) must become that command's error and leave the chain
  usable; one of the unit claims.
