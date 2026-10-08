# B137 — plan

## Open to veto

Prepared under a lead on 2026-10-09; the maintainer was not asked.
Each row is a default the executor follows unless he vetoes it.

| # | Default taken | Why | The alternative |
| --- | --- | --- | --- |
| 1 | The shape: `start()` answers a `Future` through frb's `#[frb(stream_dart_await)]`, and `BridgeCoreClient` starts its lane from that future. | One attribute, a regeneration and the client: no new dependency, no hand-written handler, no message change. It closes the re-subscribe and the cold start alike, because `actor::start` returns only once the sink is installed or the slot is filled. | An ordered frb handler for `start` and every `dispatch` (larger, kept across frb bumps); announce on subscribe (a second source, and the cold start still answers `NotStarted`). |
| 2 | `BridgeCoreClient.starting` stays a synchronous factory. `main.dart`, `CoreClient` and every screen are unchanged; `events` exists at once and is fed from the stream once the future answers. | The core raises nothing before the first command, and the first command now goes after the future, so a listener attached at once misses nothing. | `await` the start in `main()` before `runApp`: simpler client, but the first frame waits for the database to open. |
| 3 | A failed `start()`: the client handles the future's error (nothing uncaught), the lane goes on after it, and each command answers what `dispatch` answers, `NotStarted` today. | Which reason a person is shown is `B049`'s whole task. B137 only stops the error escaping, which awaiting forces anyway. | Every command throws the start's own `CoreUnavailable` (`B049`'s first criterion, done here). |
| 4 | No new Rust test through the process's `ACTOR` slot. | `actor::start`'s promise — it returns after the re-subscribe is served, or after the slot is filled — is read at the line, and `a_second_start_re_subscribes_and_re_installs_the_store` pins the re-subscribe half at `Actor` level. A test that fills the global slot races `a_command_before_the_first_start_is_core_unavailable`, which needs it empty, in the same test process. | A test in its own process (`tests/`) — `actor` is `pub(crate)`, so it would need `start`/`dispatch` from `api.rs` and a `StreamSink`, which needs Dart. |
| 5 | The test that must fail at `4c3c7f6b` is a shell test with a held `start()` answer. The real-bridge race is not forced; the log says why. | Which frb executor reaches the slot first is timing; a loop of hot restarts on the host is a flaky gate. The ordering now lives in the client, where a fake can hold it. | A stress test on the host over `tool/measure`, run N times. |
| 6 | The bindings page's claim that `start()`'s error is "its first event" is corrected in this task, not filed. | The section is rewritten anyway (criterion 4), and frb 2.13 sends that error to the unawaited call future, not the stream. | File it as its own doc task. |

Held for the maintainer: none. No ADR changes. ADR-0038 "One writer,
and what it serialises" says commands are answered in the order they
were sent. This task makes that true for the first command as well.

## Analysis

What the code does at `4c3c7f6b`:

```yaml
core/bindings/flutter/src/api.rs:45-63
  start: a plain fn with a StreamSink; generated as wrap_normal, a job
  on frb's thread pool (frb_generated.rs, wire__crate__api__start_impl)
core/bindings/flutter/src/api.rs:78-82
  dispatch: pub async fn; generated as wrap_async, a task on frb's
  tokio runtime (wire__crate__api__dispatch_impl)
core/bindings/flutter/src/actor.rs:189-202  actor::start
  locks the slot; an actor there: resubscribe, which posts the
  envelope and blocks until the loop has served it; none: spawn, which
  returns once the database opened; the slot is filled before return
core/bindings/flutter/src/actor.rs:209-217  actor::dispatch
  locks the slot, clones the actor or answers NotStarted, posts
mobile/packages/keepclone_core/lib/src/rust/frb_generated.dart
  crateApiStart: RustStreamSink created, executeNormal(...) unawaited,
  sink.stream returned at once. A Rust Err completes the unawaited
  future with an error: uncaught, not on the stream
mobile/lib/core/core_bindings.dart:21-67
  CoreBindings.start answers Stream<CoreEvent>; the doc comment says
  the verdict arrives on the stream
mobile/lib/core/bridge_core_client.dart:25-121
  the lane: _lastAnswered starts as Future.value(), so the first
  command goes to dispatch at once; events = raised.handleError(..)
  .asBroadcastStream()
mobile/lib/main.dart:56-61   BridgeCoreClient.starting, then runApp
mobile/lib/main.dart:128-132 PhaseRoute.initState listens, then sends
  Command.start (startSession)
```

The race: the pool job (`start`) and the runtime task (`dispatch` of
`Command.start`) lock the slot in whichever order their executors
reach it. If `dispatch` wins on a re-subscribe, `Command.start`'s
events go to the sink about to be dropped. If it wins on a cold start,
it answers `NotStarted`. The order is fixed in the shell: Dart learns
when the Rust `start` has returned, and sends nothing before it.

`stream_dart_await` (frb codegen 2.13.0, `api_impl_body.rs:60-68`)
changes only the Dart half: `Future<Stream<CoreEvent>> start(...)
async { final sink = ...; await handler.executeNormal(...); return
sink.stream; }`. The awaited call completes when the Rust function
returns, with its `Err` thrown as the generated `CoreUnavailable`.

## Implementation Strategy

1. `api.rs`: put `#[frb(stream_dart_await)]` on `start`, and say in
   its doc comment that the Dart side answers once the core is started
   or re-subscribed, and throws `CoreUnavailable` otherwise.
2. Regenerate the bindings (`doc/toolbox.md`,
   `flutter_rust_bridge_codegen generate`), after rebasing onto `B183`.
3. `core_bindings.dart`: `CoreBindings.start` and
   `GeneratedCoreBindings.start` answer `Future<Stream<CoreEvent>>`;
   the doc comment says the future answers once the core has started
   or re-subscribed, and how a failure arrives.
4. `bridge_core_client.dart`: the lane starts from the start's
   answer, however it answered; `events` is fed from the stream once
   it is there, with no error ever on it; the start's error is
   handled. Rows 2 and 3 of the veto table bound this. How the class
   takes the start's answer (a constructor argument, a second
   constructor) is the executor's call; the lane tests keep their
   claims, and a mechanical change to how they build the client is
   fine.
5. Tests, by claim (the executor picks the mechanism):
   - a command sent before `start()` answered reaches the bindings
     only after it answered — it fails against the client at
     `4c3c7f6b`;
   - a command answered by its own call (`Devices`, `RevokeDevice`,
     `AttachmentBytes`) waits for `start()` as well;
   - a listener attached to `events` before `start()` answered gets
     every event raised after it;
   - a `start()` that fails leaves no uncaught async error, `events`
     carries no error, and a command afterwards throws
     `CoreUnavailable` — the existing "a core that will not start
     leaves no error on the stream" test is updated to the new shape
     of the fake, not deleted.
6. Docs, in the same pass:
   - `core/doc/architecture/bindings.md`: "It does not order
     `start()`" says what is now true (the shell orders it: no command
     before `start()` answered); "`start()` answers a `Stream`, and
     the error is its first event" is rewritten for the `Future` and
     the thrown error, and its heading states the new claim; the
     "untested by design" sentence about a `send()` racing the first
     `start()` is removed or corrected; the "Two `dispatch` calls"
     section's mention of `start()` holding the slot (T052) is checked.
   - Doc comments: `api.rs` `start`, `CoreBindings.start`,
     `BridgeCoreClient` and its `starting` factory, `_theVerdictOnStart`
     (it may become dead), `CoreClient.events`.
   - `tool/measure/core_bridge_test.dart`'s re-subscribe test only if
     its comments name the old shape.

## Files to Modify

```yaml
core/bindings/flutter/src/api.rs:
  the attribute on start, and its doc comment
core/bindings/flutter/src/frb_generated.rs:
  regenerated; may come out unchanged (the attribute is Dart-side)
mobile/packages/keepclone_core/lib/src/rust/**:
  regenerated; start's signature and body
mobile/lib/core/core_bindings.dart:     the seam's start answers a Future
mobile/lib/core/bridge_core_client.dart: the lane starts after start()
mobile/lib/core/core_client.dart:       doc comment on events, if it
                                         still names the stream's error
mobile/test/core/core_client_test.dart: the two fakes' start, the new
                                         tests, the updated start test
core/doc/architecture/bindings.md:      the sections named in step 6
```

## Task Checklist

1. Rebase onto `main` with `B183` merged; check the assumptions below.
2. The attribute in `api.rs`; regenerate; hash the generated files
   before and after, as `bindings.md` "What is committed, and why"
   says, and confirm only `start` changed.
3. `core_bindings.dart`, then `bridge_core_client.dart`.
4. The tests in step 5, the failing one first against the old client.
5. The docs in step 6.
6. The gates, then `tool/measure` on the host.
7. `50-result.md` with a `## Device check` section (below).

## Boundaries

- **No message change.** `application/messages.rs`, `CoreEvent`,
  `Command` and `Reply` are not touched: no "subscribed" event.
- **`actor.rs` is not changed.** Its `start` already returns at the
  right moment; the lock, the re-subscribe's wait (`T052`) and the
  dead-actor recovery (`B047`) are other tasks.
- **`dispatch` stays `pub async fn`.** `B169` made it async so a
  parked download holds no thread.
- **No hand-written frb handler and no new crate or package.**
- **Which `CoreUnavailable` a command throws after a failed start does
  not change** (`B049`). The start screen's words do not change.
- **`main.dart`, `PhaseRoute` and every screen are not changed**, and
  `CoreClient`'s two members keep their types.
- **The generated files are regenerated, never edited or merged by
  hand** (`bindings.md`, "`api.rs` and the two generated halves are a
  serial merge point").
- **`frontend/` is not touched.**

## Shared with work in flight

```yaml
B183 (in progress):
  shares: core/bindings/flutter/src/frb_generated.rs and
          mobile/packages/keepclone_core/lib/src/rust/** (its messages
          regenerate them)
  so: this is a binding change and lands alone in the message slot,
      after B183; B137 rebases onto B183 and regenerates, it never
      merges a generated file
T115 (keepclone-sync only):          no file in common
B147 (keepclone-sync, status.rs,
      sync_words.dart):               no file in common
```

Rebase onto all three before the first edit; only `B183` can
conflict. No migration is needed.

## Definition of done

Product checks (`doc/toolbox.md`):

```bash
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd core && cargo build -p keepclone-flutter
cd mobile/packages/keepclone_core && fvm flutter test
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
cd mobile && fvm flutter test tool/measure   # needs a backend and the
                                             # second device's binary
grep -rn "^import 'package:keepclone_core" mobile/lib | wc -l
```

Assumptions about the tree, to check before the first edit:

- `bindings.start` is called in `bridge_core_client.dart` alone, and
  `CoreBindings` is implemented by `GeneratedCoreBindings` and the two
  fakes in `mobile/test/core/core_client_test.dart` alone.
- `actor::start` fills the slot, or has the re-subscribe served,
  before it returns `Ok` (`actor.rs:189-202`).
- frb is still 2.13.0 on all three sides, and its codegen still
  honours `stream_dart_await` as read above.
- `B183` did not touch `api.rs`, `core_bindings.dart` or
  `bridge_core_client.dart`.
- Nothing listens to `CoreClient.events` expecting an error.

## Device check

The race cannot be forced on a phone, so the phone shows no
regression, not the fix:

- Debug build on a phone: cold start, then a hot restart. Each time
  the first screen draws its phase, and the status line appears
  without a sync or an edit.
- Android 11 or below (or the emulator at API 30): open the app, back
  at the root, open it again. The status line appears, and a pending
  copy review, if one is waiting, is offered again.

## Risks

- **A `start()` that never returns now holds every command.** Before,
  a re-subscribe stuck behind a command the old isolate left waiting
  on its secure store held `Command.start` too, so nothing new is
  stuck; but the start screen now waits with no command out. What
  shows it: the start screen stays on "starting" with nothing in the
  log after `start`.
- **`events` built from a future** could drop events raised between
  the future's answer and the stream's subscription. The core raises
  nothing before the first command, and the first command goes after
  the future, but the test on early listeners is the check.
- **The regeneration changes more than `start`.** A changed generator
  version or a stale tree shows in the hash comparison; stop and say
  so rather than commit it.
- **`B049`'s context goes stale.** Its "the stream's error" route no
  longer exists; noted in the description's Neighbours, not edited
  there.
