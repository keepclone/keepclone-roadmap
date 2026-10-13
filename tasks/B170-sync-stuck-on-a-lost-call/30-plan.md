# B170 plan

## Open to veto

Prepared under a lead; the maintainer was not in the session. Each row
is a default taken; the lead or the maintainer may overturn it.

```yaml
1:
  chosen:   a lost pass ends PassEnded::Refused with Failure::Internal,
            recorded as a failed attempt that arose on this device
            (Cause::ThisDevice), offline left as it was
  rejected: hand the engine an Unreachable answer, so the pass ends
            offline
  why:      offline is an expected state the app never reports; a
            panic is a defect. Read as offline, a panic on every pass
            would show "offline" for ever and never reach the at-risk
            headline ("Sync has not finished on this phone") a fault
            on this device earns after a day (ADR-0032)
2:
  chosen:   one new entry on the facade, call_lost(ticket), on
            Application and Session beside arrived; routed by ticket
            as arrived is
  rejected: a public Arrival::lost(ticket) carrying a made-up answer;
            the actor answering a parked command by itself
  why:      the actor holds reply channels by parked id, not by
            ticket, and cannot end a pass; the routing by ticket
            already lives in calls.rs
3:
  chosen:   a new AccountError variant for it ("a call to the server
            ended without an answer"), with a log kind word of its own
            at error level
  rejected: reuse AccountError::Record
  why:      Record means a local record would not read or write; the
            log line would name the wrong fault
4:
  chosen:   the panic's message is dropped; neither the reply nor the
            log carries it
  rejected: carry it into the log line
  why:      it comes from reqwest, hyper or rustls and may name the
            server's address, which the log never carries
            (pass_log.rs, ADR-0001, doc/security.md)
5:
  chosen:   the engine is told as for a cancel (record_cancel,
            transfer_cancel): what the steps committed stays, the rest
            stays owed, a batch is sent again under the same change ids
  rejected: a new engine path for a lost call
  why:      a cancel is the one early end the engine has, and what it
            leaves is what a process killed mid-push leaves; nothing in
            keepclone-sync changes
6:
  chosen:   a lost parked command is answered with calls.rs's existing
            lost_call() reply (Failure::Internal) and raises no event.
            A lost picture download puts nothing off: no wait is
            started, and its slot goes to the next picture
  rejected: count a lost download as a stalled one
  why:      a stall is the server's slowness and starts a wait; a
            panic says nothing about the server
7:
  chosen:   a lost revocation answers Refused, though the server may
            have revoked the device
  rejected: read the list again inside the core first
  why:      the devices screen reads the list again on its next load,
            which shows the truth; an extra call for a defect path
8:
  chosen:   no outer time limit on a call; a call that never ends is
            the request bounds' (B144). bindings.md says why
  rejected: a deadline per call in the actor
  why:      a picture download's body has no whole bound by design and
            an upload's grows with its bytes (about 53 min for 50 MiB
            at the 16 KiB/s floor), so any outer limit either cuts a
            slow picture or never fires for anything else
9:
  chosen:   the panic is caught inside the spawned task, with no new
            dependency (std::panic::catch_unwind around the call's
            poll, or the call as a task of its own whose JoinError says
            is_panic); an abort still drops the call and posts nothing
  rejected: futures::FutureExt::catch_unwind; the loop selecting over
            its JoinHandles beside the inbox
  why:      the first is a new direct dependency for ten lines; the
            second puts a select and a handle-to-ticket map into the
            loop
10:
  chosen:   a panic in a call awaited inside a command (the exit flush,
            Session::dispatch's inline drive) stays the actor-thread
            case: the thread dies, commands answer Stopped, start()
            spawns a fresh one
  rejected: catch those too
  why:      already answered rather than hung (bindings.md, "One
            start() over a thread that died")
11:
  chosen:   docs: a new heading in bindings.md with a trap block, a
            sentence in application-api.md's "Nor does it send any
            call", the calls.rs module table
  rejected: edit sync.md's "Every request is bounded by phase"
  why:      that section is still true; B162 is editing sync.md now
12:
  chosen:   the title keeps "or never ends"
  rejected: retitle to panics only
  why:      the person's story is the stuck sync; this task closes the
            panic and records why the never-ending call is already
            closed by B144
```

No SIGNAL: each row above has an obvious default, none is hard to undo
(nothing is stored or sent differently), and no ADR or principle is
broken.

## What the person sees

```yaml
today (a call panics; a call that never ends is the same):
  record pass: the schedule says a pass is in flight and names no next
               one until the app goes to the background, goes away or
               signs out. Sync now spins on the sync screen until then;
               every SyncPass and SyncNow is coalesced into the stuck
               pass. Edits stay on the phone. If the call was a push,
               the status says Uploading the whole time
  transfer:    no picture moves until the app is left
  device list: the devices screen never fills
  revocation:  the revoke never answers
  picture:     the tile keeps its placeholder; two lost downloads hold
               both drawing slots, so no picture asked by a screen
               downloads, and a transfer downloads nothing meanwhile

after (a call panics):
  record pass: ends at once, PassFinished Refused { Internal }, after
               a StatusChanged. Sync now stops spinning. The next pass
               is due on the usual interval (5 s) and sends again what
               was owed. Status: last attempt failed, health Blocked,
               quiet; after a day of this, the at-risk headline "Sync
               has not finished on this phone". The log gets one error
               line ("Notes sync failed (...)"), two for a run
  transfer:    the same, in the pictures' slot; pictures owed stay owed
  device list: refused; the screen shows its refusal sentence
  revocation:  refused; the next load of the list shows the truth
  picture:     refused; the tile keeps the placeholder (every failure
               but a hash mismatch draws it), its slot goes to the next
               picture, and the tile's next ask downloads again

a call that never ends: unchanged; the request bounds end it (B144)
```

## Analysis

What the code does at 0119513b.

```yaml
core/bindings/flutter/src/actor.rs:
  70-88    Envelope: Dispatch, Resubscribe, Arrived(A)
  325-353  Served: serve, arrived, take_call, calls_in_flight,
           take_answers; implemented by Session (355-385) and by the
           tests' StandIn (828-955)
  420-469  the loop: one envelope at a time; Arrived goes to
           session.arrived, then follow_the_calls, push, answer the
           parked
  471-500  follow_the_calls: spawn_local per ticket; the task awaits
           the call and posts Arrived through a weak sender. A panic
           in the call ends the task: tokio keeps the panic in the
           JoinHandle, nothing is posted, the loop goes on. The handle
           is held by ticket and aborted once calls_in_flight stops
           naming it
  165-178  a panic on the actor thread itself drops the inbox, and
           every command answers Stopped
core/crates/keepclone-core/src/application/calls.rs:
  95-99    Arrival { ticket, answer }: fields pub(super), so a binding
           cannot make one
  357-384  calls_in_flight; arrived routes by ticket: record pass,
           transfer pass, else a parked command; nothing for an
           unknown ticket
  392-400  refuse_parked: how a closing account answers every parked
           command
  463-518  command_arrived: per Waiting kind; a drawing's download
           (Bytes) restates the status
  569-579  lost_call(): Refused { Internal }, for a parked command
           whose call was taken and never answered
core/crates/keepclone-core/src/application/record.rs:
  117-128  record_arrived: engine record_answer, then after_record_step
  136-150  cancel_record: engine record_cancel, PassFinished Cancelled,
           no attempt recorded
  161-188  after_record_step: an Err(error) in the step ends the pass
           through record_refused (235-240): the attempt is recorded,
           the events come in the fixed order, PassFinished last
core/crates/keepclone-core/src/application/transfer.rs:
  84-95    transfer_arrived
  114-125  cancel_transfer
  156-185  after_step: an Err(error) ends the transfer refused,
           recorded in the transfer's slot
core/crates/keepclone-core/src/application/sync.rs:
  186-197  record_refusal, record_transfer_refusal
  296-320  refused(): any AccountError not named there is
           Cause::ThisDevice, offline left as it was
core/crates/keepclone-core/src/application/pass_log.rs:
  110-140  Said::refused and kind_of: the words of a refused ending;
           an unnamed error is "other"
core/crates/keepclone-core/src/application/session.rs:
  549-576  calls_in_flight and arrived delegate to the open
           Application; nothing when no account is open
core/crates/keepclone-core/src/account.rs:
  762-848  AccountError; no binding names it
core/crates/keepclone-sync/src/pass.rs:
  282-284  record_cancel: self.record = None
core/crates/keepclone-sync/src/transfer.rs:
  450-452  transfer_cancel: self.transfer = None
```

The core never sees the panic: it happens where the binding polls the
call. So the binding catches it and tells the core which ticket was
lost, and the core ends whatever waits on that ticket.

## Implementation Strategy

1. **Core.** `Application::call_lost(ticket) -> Vec<CoreEvent>`,
   routed as `arrived` is:
   - the record pass's ticket: the engine is told as for a cancel, and
     the pass ends through the same path as a step that returned an
     error, with the new `AccountError` variant. So the attempt is
     recorded, the status restated, the log line written, and
     `PassFinished { Refused { Internal } }` comes last;
   - the transfer's ticket: the same, in the transfer's slot;
   - a parked command's ticket: its entry removed, `lost_call()`
     pushed to its answers, no event;
   - any other ticket: nothing.

   `Session::call_lost` delegates while an account is open and does
   nothing otherwise. The new `AccountError` variant gets its own kind
   word in `pass_log.rs` at error level. `refused()` in `sync.rs`
   already reads it as this device's.
2. **Binding.** The spawned task catches a panic in its call and posts
   the ticket as lost: a new envelope, served like `Arrived`
   (`call_lost`, then `follow_the_calls`, the push and the parked
   answers). `Served` gains the matching method. An aborted call still
   posts nothing. No change to `api.rs` or the generated halves.
3. **Docs.** As in the files below.

Shapes rejected on the way are in the veto table (rows 1, 2, 8, 9).

## Files to Modify

```yaml
core/crates/keepclone-core/src/application/calls.rs:
  call_lost and its routing; the module table gains the line
core/crates/keepclone-core/src/application/record.rs:
  the record pass's lost end
core/crates/keepclone-core/src/application/transfer.rs:
  the transfer's lost end
core/crates/keepclone-core/src/application/session.rs:
  Session::call_lost
core/crates/keepclone-core/src/account.rs:
  the AccountError variant
core/crates/keepclone-core/src/application/pass_log.rs:
  its kind word
core/bindings/flutter/src/actor.rs:
  the catch in follow_the_calls, the envelope, Served's method and
  Session's impl of it; the module doc; the tests and the StandIn
core/crates/keepclone-core/tests/application_record.rs:
  the record pass and device list cases below
core/crates/keepclone-core/tests/application_transfer.rs:
  the transfer and picture download cases below
core/doc/architecture/bindings.md:
  a heading of its own after "The actor thread owns the runtime",
  stating the claim (a call that panics ends what waits on it, as a
  refusal), with a trap block binding actor.rs and calls.rs; it says
  why a call that never ends needs nothing more (veto row 8) and
  that a panic awaited inside a command is the thread's case
core/doc/architecture/application-api.md:
  "Nor does it send any call": a call that ended without resolving
  is handed back through call_lost
```

## Task Checklist

1. Check the assumptions below against the tree.
2. Write the actor test for a record pass whose call panics and see it
   fail at 0119513b (the pass never ends within the bound).
3. Core: the variant, its log word, `call_lost` on `Application` and
   `Session`, the pass ends and the parked answer.
4. The core cases below, each shown to fail without what it guards.
5. Binding: the catch, the envelope, the `Served` method; the actor
   cases below.
6. Docs.
7. The core gate.

### What the tests must prove

Each is a claim; the executor picks the setup and the mutation. In the
core a call is held by not polling it (the header of
`application_record.rs`), so a lost call is one taken, dropped and
reported by its ticket; no panic is needed there.

Core, `keepclone-core/tests` over `TwoDevices` and `FakeServer`:

- A record pass whose call is lost ends once, refused with
  `Failure::Internal`, under its own command id, with `StatusChanged`
  before it. Afterwards nothing is in flight, the schedule names the
  next pass, and a `SyncPass` starts a new pass with a call of its own.
  (`application_record.rs`)
- A push lost after the server stored it is sent again on the next
  pass and the account holds its rows once; a second device sees the
  note once. If an existing cancel case already proves this for a
  cancel, one case for the lost call is enough.
  (`application_record.rs`)
- After a lost call the status says the last attempt failed and is not
  offline, and the log line is at error level and names the lost call,
  not "offline". (`application_record.rs`)
- A transfer whose call is lost ends refused; the picture it was
  uploading goes up whole on the next transfer; the schedule names the
  next transfer. (`application_transfer.rs`)
- A device list whose call is lost is answered refused through
  `take_answers`. (`application_record.rs`, beside
  `dispatching_a_parked_command_answers_it_and_leaves_a_pass_waiting`)
- With both drawing slots held by lost downloads, each ask is answered
  refused and the next picture's download is handed out; the lost
  picture is not put off, so its next ask downloads.
  (`application_transfer.rs`)
- A lost ticket nothing waits on (a cancelled pass's) writes nothing
  and raises nothing.

Binding, `actor.rs`'s own tests over the `StandIn`:

- The fake: the `StandIn` gains a call that panics when the test
  releases it (today each held call only waits), and its `Served`
  method for a lost ticket ends its pass refused or answers its parked
  command refused. Nothing else in the repository fakes a panic.
- A pass whose call panics: its `PassFinished` (refused) reaches the
  sink within `A_WHILE`, and the next `SyncPass` starts a new pass,
  not coalesced. Red at 0119513b.
- A parked command whose call panics is answered within `A_WHILE`, and
  a keystroke sent after it is answered: the loop goes on serving.
- A cancelled pass whose aborted call would have panicked posts
  nothing: the existing `a_cancelled_passs_call_is_dropped_and_never_answers`
  still holds.

## Boundaries

- **No change to the core's messages** (`application/messages.rs`:
  `Command`, `Reply`, `CoreEvent`, `PassEnded`, `Failure`), to
  `core/bindings/flutter/src/api.rs`, to the generated halves
  (`frb_generated.rs`, `mobile/packages/keepclone_core/lib/src/rust/`)
  or to anything under `mobile/`. `Failure::Internal` and
  `PassEnded::Refused` already say it; a new variant would need a
  regeneration and a build slot.
- **Nothing in `keepclone-sync` changes.** The engine is told through
  `record_cancel` and `transfer_cancel` as they are; `Unreachable`,
  the adapter and `RequestBounds` are B162's, B211's and B214's.
- **`arrived` and the paths it routes to keep their behaviour.** A
  lost call is a new entry beside them, not a made-up answer through
  them.
- **A cancel still records no attempt** (`cancel_record`,
  `cancel_transfer`): only the lost path records one.
- **The loop still waits at its inbox, never at the network**, and an
  aborted call still posts nothing (`follow_the_calls`'s stale
  tickets).
- **No new dependency** in any `Cargo.toml` (veto row 9).
- **The panic's message reaches no reply, event or log line** (veto
  row 4).
- **`sync.md` is not edited** (veto row 11).

## Definition of done

Product checks (`doc/toolbox.md`):

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cairn context core/bindings/flutter/src/actor.rs
```

No device step: a panic in a call cannot be produced on a phone without
a fault injector, and the shell does not change. No Flutter or codegen
row: nothing that crosses the binding changes.

Assumptions about the tree, checked before the first edit:

- `Served` has two implementations, `Session` in `actor.rs` and the
  tests' `StandIn`.
- No binding and no other crate matches on `AccountError`; its users
  outside `keepclone-core/src` are that crate's own tests.
- The `refused()` match in `sync.rs` and `kind_of` in `pass_log.rs`
  end in a wildcard arm, so the new variant compiles there unchanged.
- `lost_call()` in `calls.rs` is used by `Application::dispatch` only.
- The change adds no new public type name to `keepclone-core`, so the
  generator's "randomly pick one" row is not the question. If the
  executor adds one, that row is run.
- `F150` and `F151` are done (archive).

## B162 (in execution on another tree)

B162 changes `keepclone-sync` (`pass.rs`, `push.rs`, `http.rs`,
`ports.rs`, `store.rs`, a migration, the fake server) and `sync.md`,
`account.md`, `storage.md`, `deletion.md`, `sync-loop.md`. No file in
this plan is in its list. Where its landing moves a line here:

- `keepclone-sync/src/pass.rs:282` (`record_cancel`, named in the
  Analysis) may move; the call is unchanged.
- A lost push, told to the engine as a cancel, leaves its records
  flagged "may be stored" (B162's `push_unanswered`), as any cancelled
  push does under B162. That is the right reading for a panic, and no
  case here asserts the flag.
- B162's fake `lose_next_push_answer` changes from a 503 to "stored,
  body lost". The "stored once" case here should not use it: driving
  the push call to the server and then reporting it lost holds on
  both sides of B162.
- `Unreachable` gains `NotConnected`. This plan does not match on
  `Unreachable`, so nothing here moves.

## Risks

- **A panic that leaves state poisoned** (a lock in the HTTP client's
  pool) can make every later call panic too. Each pass then ends
  refused every 5 s, not stuck; the log collapses the run into two
  lines and the status reaches the at-risk headline after a day. That
  is the intended reading of a defect.
- **A lost revocation may have been applied** on the server (veto row
  7). The person sees a refusal and then, on the next load, the device
  gone.
- **The browser's worker (F099) spawns calls the same way** when it
  comes. The trap block on `bindings.md` is what tells its preparer to
  catch there too; F099 is not changed here.
- **F152** (backlog) adds parked commands to the same loop. They
  inherit the lost path through the routing by ticket; nothing here
  depends on it.
- **A picture download that trickles one byte inside each 30 s window
  never ends** by design of B144's bounds; it holds its slot as it
  does today. Not this task's.
