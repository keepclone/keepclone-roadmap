# Plan: T096

Prepared against `main` at `0119513b`; line numbers are from that
commit. Prepared under a lead, with the maintainer away: every open
point took the default below, and each is a row to veto.

## Open to veto (defaults taken in preparation)

```yaml
V1_shape:
  default: the seal (step 8) and the compaction (step 12) run in
    pieces with no network between two pieces; the push stays one batch
  rejected: seal K, push K, seal the next K on the ack's step
  why: it bounds every step for any backlog, but changes the one-batch
    push, the echo rule (an ack contiguous with the cursor), the pull a
    batch's refusals ask for and the full account's fold - and makes a
    phone send 50 requests for 500 notes. The measured stall is the
    seal and, likely, the compaction
V2_piece_size:
  default: a piece ends after 10 records, or once 8 ms have passed on
    the engine's clock since it began, whichever comes first, and always
    after at least one record (RECORDS_PER_STEP = 10,
    STEP_BUDGET_MILLIS = 8, in pass.rs). The same rule for the seal and
    the compaction
  why: 390 ms for 500 notes is at most 0.8 ms a note on the host, so 10
    is at most 8 ms - half a frame, leaving the rest for the step's own
    work (the open notes' refresh, the restate) and the keystroke's
    ~2 ms. The count keeps tests on a fake clock exact; the clock caps a
    piece of long-history notes, which a count alone would let run to
    tens of ms. The transfer's 30 s budget reads the same clock
    (transfer.rs:107, 492-494). A clock jump only shortens a piece or
    leaves the count to end it
  rejected: a count alone (heavy notes break the bound; a known limit
    the tests would not see); a time budget alone (a fake clock never
    moves, so tests could not pin a piece); a byte budget (needs a
    figure nobody has measured)
  executor: may lower either number if the measurement shows a piece
    over the bound; raising them is back to the lead
V3_bound:
  default: 16.7 ms, one frame at 60 Hz (T094's threshold). The core's
    longest step and the bridge's slowest keystroke are each held under
    it, on the development host, release build
V4_no_phone_run:
  default: no phone or emulator run gates the task
  why: T094 measured the Galaxy S23 at the host's speed on the core's
    paths (steady Edit 8.5 ms against the host's 9.0)
V5_how_a_pass_resumes_with_no_network:
  default: a step that has more to seal or compact ends in
    RecordStep::Continue, and the pass parks as on a call. The
    application hands the binding a Call that answers at once; the actor
    spawns it like any call, and its answer is posted to the inbox
    behind every command already queued. The answer goes to
    SyncEngine::record_continue
  why: the actor (bindings/flutter/src/actor.rs 420-497) already serves
    queued envelopes before a call's answer, and treats Call and Arrival
    as opaque. Nothing in the binding or the shell changes
  rejected: the application looping the pieces itself (no keystroke
    could land between them); a new envelope kind in the actor (a
    binding change, for what the call path already does)
V6_which_records_a_pass_seals:
  default: the ids records_owing(now) names when the sealing starts,
    in its order, kept on the pass's plan; then, once those are sealed,
    the ids records_cutting names. Each piece re-reads each record in
    its own transaction and seals it if it still owes an edit (due_at
    set, not tombstoned), even when a keystroke moved its due time past
    the pass's now; a cut is sealed only as seal_carried_cut decides
    today. A record deleted meanwhile is skipped. The compaction takes
    the ids records_to_compact names when it starts, the same way, each
    re-checked for busy in its piece
  why: the pass seals what was due when it began, as the one
    transaction did. The open note is brought due by step 7 and stays
    in this pass however much is typed into it
  rejected: re-querying "owed by now, limit K" for each piece - a note
    typed into mid-pass would drop out of the pass, the open note
    included; and for the compaction, a limited query that skips busy
    notes can return the same busy notes for ever
V7_a_note_edited_after_its_piece:
  default: this pass's push carries the row its piece sealed. The
    edit sets due_at again, and the next pass seals it as a delta from
    the exported version the piece recorded. Nothing is lost; it is what
    happens today to an edit made while the push is out
V8_compaction_is_in_scope:
  default: step 12 is pieced too
  why: an ack that stores a checkpoint marks its note compact_due
    (apply.rs 650-669), so after 500 new notes the ack's step decodes
    and rewrites 500 notes. The 390 ms run's mean (4.0 ms against a
    median of 2.1) leaves ~250 ms of waiting besides the slowest
    keystroke: this is the likely second long step
V9_not_split:
  default: one step each, as today - the exit flush's seal
    (seal_gate_and_push, pull_stopped), bootstrap, the full account's
    fold (fold_queued_into_checkpoints), the re-seal after a behind
    checkpoint (reseal_after_pull), the gate, the push's request, the
    ack (record_ack)
  why: the exit flush and bootstrap run inside one command (Background
    or GoingAway, application/sync.rs 427-500; OpenAccount, session.rs
    409-445) that holds the core across their network waits as well,
    when nobody is typing; the fold runs
    only on a full account once a minute; the re-seal names only the
    refused records; the gate, request and ack are what keeping one
    batch costs
V10_goal_narrowed:
  default: the Goal says "with 500 notes owed" and "the seal and the
    compaction no longer grow with the backlog", where it said "however
    many notes are owed"
  why: with one batch, the gate, the request and the ack still grow
    with the backlog; at 10,000 owed notes they are one long step each.
    application-api.md says so beside the figures. Bounding them is V1's
    rejected shape, a task of its own if the lead wants it
V11_an_ack_or_gate_over_the_bound:
  default: if the measurement shows the ack's step or the gate-and-
    request step over 16.7 ms at 500 notes, make it cheaper inside its
    own transaction (cached statements; gate_hold reading the one column
    it needs rather than the whole record); if still over, stop and
    report to the lead with the figure. Not split here
V12_adr_0038_unrevised:
  default: no ADR edit. "One writer, and what it serialises" holds: the
    owner serialises storage transactions, and a piece is one. sync.md
    and application-api.md say that a step may also end with no call
V13_no_message_binding_or_shell_change:
  default: messages.rs, the Flutter binding (api.rs, actor.rs, the
    generated code) and mobile/ do not change. mobile/tool/measure is
    run, not edited
V14_the_bound_covers_the_pass:
  default: the 16.7 ms bound covers the pass's own work (measured in
    memory); on a file the remaining 15 to 35 ms is SQLite's automatic
    checkpoint and the log's emptying at the pass's end, filed as B232
  rejected: change the checkpoint size or timing in this task (a
    storage-wide change, outside the Boundaries)
  by: the lead's decision during execution, open to the maintainer's
    veto
```

## Analysis

```yaml
the long step (keepclone-sync, src/pass.rs):
  420-434 refetched: keep_account_records, seal_open_records(now),
          seal_owed(Some(now), Allowed), gate, plan.sealed_at = now,
          push - all in the step that took the last page or refetch
  438-447 push_done: compact_idle_notes, last_completed_pass; reached
          from push_answered -> delivered (push.rs 115-129), from the
          retry and from push's early ends (push.rs 55-67)
  133-139 RecordStep { Call(Request), Ended(PassOutcome) }
  148-183 RecordPlan { pass, sealed_at, out: Option<Out> }; Out is the
          call a parked pass waits on
  223-236 drive: sync_pass and flush_on_exit loop record_answer over
          the engine's own port
  264-276 record_answer takes the plan, steps, after_record_step
          (311-320) ends the pass when no call is left out
the seal (src/seal.rs):
  39-71   seal_owed: one transaction, every records_owing(due_by) row
          through Sealer::seal, then records_cutting when checkpoints
          are allowed. Sealer reads the cursor in the same transaction
          (a checkpoint's pulled_through_seq) and the kept copy of an
          open record (export_of, 297-327)
the compaction (src/compact.rs 21-46):
  one transaction over records_to_compact; skips open, queued and
  quarantined notes; decodes, compacts to the horizon, rewrites
store.rs: records_owing 185-197 (ORDER BY due_at, record_id),
  records_to_compact 229-242; records_cutting below it
engine.rs 920-931: seal_open_records brings each open record due
the account (keepclone-core, src/account.rs):
  316-335 drive; 345 record_start; 361 record_answer; 384-401
          record_stepped maps RecordStep to RecordNext (612-615) and runs
          the open notes' refresh after every step
the application (src/application/record.rs, calls.rs):
  record.rs 119-128 record_arrived; 161-188 after_record_step (the
          step's events, PassFinished last); 202-215 park_record (a new
          ticket per step); 293-298 take_record_call
  calls.rs 69-99 Call (a boxed future yielding Answer) and Arrival
          (ticket, answer; fields private to the application); 220-236
          take_call; 283-289 call(); 368-385 arrived routes by ticket
the actor (core/bindings/flutter/src/actor.rs 420-497):
  serve an envelope, then follow_the_calls: spawn_local every call the
  session leaves; a call posts Envelope::Arrived when it resolves,
  behind what is already in the inbox
the harnesses:
  keepclone-sync tests/record_steps.rs, deletes.rs, attachments.rs:
    drive record_start / record_answer and match RecordStep's two arms
  keepclone-core tests/application_record.rs: the held harness (a call
    is held by not polling it), over support/two_devices.rs
  keepclone-core tests/keystroke_over_a_session.rs: timed_record_steps
    (take_call, block_on, arrived, each step timed), copy_rows (rows
    straight into sync_records), what_a_command_waits_behind_a_record_pass
  mobile/tool/measure/core_bridge_test.dart 246-335: 500 notes created,
    edited and closed (close makes each due now), then SyncPass with
    keystrokes timed until PassFinished
```

## What a keystroke between two pieces sees

```text
SD  a keystroke while the pass seals 500 notes

 Dart          actor inbox / loop          application / engine
  SyncPass ---->| serve ------------------>| step: ... last page applied,
                |                          | piece 1 (10 records, 1 tx)
                |                          | -> Continue, parked
  <- Accepted   | spawn_local(call, ready) |
  Edit -------->| (queued)                 |
                |<-- Arrived, posted behind the Edit
                | serve Edit ------------->| merge (1 tx)
  <- Edited     |                          |
                | Arrived ---------------->| piece 2 ... piece 50:
                |                          | gate, request -> Call(push)
```

```yaml
its reply: at once, after the piece that was running when it arrived
the list: unmoved - a seal changes no card, so no piece reprojects
the status: a pass in flight; no Uploading until the push is out;
  StatusChanged only when the restated status differs
its note, not yet sealed: its piece seals the note with the keystroke
  in it; nothing of it stays owed
its note, already sealed: the push carries the row as packed; the
  keystroke is owed and goes in the next pass (V7)
```

## Implementation Strategy

1. **The engine gets a step with no call.** `RecordStep::Continue`:
   nothing to send; the pass is parked and in flight, and
   `SyncEngine::record_continue()` takes its next step. `Out` gains
   the two states a pass can wait in without a call: sealing (the ids
   left, and whether the cuts have been read) and compacting (the ids
   left). `record_answer` while the pass waits on a continue, and
   `record_continue` while it waits on a call, are each refused as
   `NoRecordPassInFlight` and change nothing. `drive` answers a
   Continue at once.
2. **The seal in pieces.** `refetched` keeps step 6 and step 7, reads
   the owed ids at the pass's `now` (V6) and runs the first piece in the
   same step. A piece is one transaction building a `Sealer` as
   `seal_owed` does (kept copy, cursor, horizon) and stopping per V2.
   With ids left it parks on Continue; with none it reads the cuts the
   same way, then gates and pushes as today. `seal_owed` stays for the
   exit flush and `pull_stopped`.
3. **The compaction in pieces.** `push_done` reads the compactable ids
   once and runs the first piece; with ids left it parks on Continue;
   the last piece sets `last_completed_pass` and ends the pass, as
   today. The exit flush still compacts nothing.
4. **The account and the application carry it.**
   `RecordNext::Continue` and `Account::record_continue()` (refresh
   after it, as after every step). `RecordInFlight` holds either a
   request or a continue; `take_record_call` makes a Call that
   resolves at once for the continue, and `arrived` routes its Arrival
   to `record_continue`. Call and Arrival keep their public shape.
   A piece's step raises what any step raises; it applies nothing a
   reader sees, so it reprojects no view.
5. **Measure, then document.** A measurement row in
   `keystroke_over_a_session.rs`; the bridge measurement run as it is;
   the docs below.

## Files to Modify

```yaml
core/crates/keepclone-sync/src/pass.rs:
  RecordStep::Continue, record_continue, Out's two waiting states,
  RECORDS_PER_STEP and STEP_BUDGET_MILLIS, refetched and push_done in
  pieces, drive; the module doc's step list (8 and 12) and its "steps"
  paragraph
core/crates/keepclone-sync/src/seal.rs:   a piece's seal over given ids
core/crates/keepclone-sync/src/compact.rs: a piece's compaction over
  given ids
core/crates/keepclone-sync/src/store.rs:  id-only reads for the owed,
  cutting and compactable records, if the executor wants them
core/crates/keepclone-sync/src/lib.rs:    export the two constants
core/crates/keepclone-sync/src/push.rs:   only V11's in-transaction
  cost fix, if the measurement asks for it
core/crates/keepclone-core/src/account.rs: RecordNext::Continue,
  record_continue, drive
core/crates/keepclone-core/src/application/record.rs, calls.rs:
  the continue's call and its routing
tests:
  keepclone-sync tests/record_steps.rs (new tests), deletes.rs and
  attachments.rs (the third arm only)
  keepclone-core tests/application_record.rs (new tests),
  keystroke_over_a_session.rs (the measurement row)
docs:
  core/doc/architecture/sync.md - "The pass": steps 8 and 12, and "The
    pass is steps, and the network is between them" (a step may also
    end with no call)
  core/doc/architecture/application-api.md 2126-2156 - "a push's step is
    its seal or its ack", the figures, the slowest-keystroke sentence,
    and what still grows with the backlog (V10)
  doc/toolbox.md - the keystroke_over_a_session row lists the new
    measurement
```

## Tests: the claims

The executor picks the setup and the mutation that turns each red.

```yaml
keepclone-sync, tests/record_steps.rs (the engine over the fake server):
  - a sync with more than 10 owed records seals at most 10 per step,
    takes no call between those steps, and sends every one in a single
    push; the pass ends Completed
  - a piece ends early once the engine's clock has moved past the
    budget, after at least one record
  - a push that stored more than 10 checkpoints is followed by
    compaction steps of at most 10, and every note is compacted by the
    end
  - a sync with at most 10 records to seal and to compact, on a clock
    that does not move, takes the same calls and steps as before: no
    Continue
  - between two pieces the pass is in flight: record_start is refused;
    a continue while a call is out, and an answer while a continue is
    out, are refused and change nothing
  - a pass cancelled between two pieces leaves the sealed rows queued
    and the rest owed; the next pass sends each record once
keepclone-core, tests/application_record.rs (the held harness):
  - a keystroke sent while a continue's call is held is answered, and
    the next piece runs only when that call is answered
  - a note edited between two pieces, before its own, reaches the other
    device with the edit after this pass, and owes nothing
  - a note edited after its piece: this pass sends the packed state,
    the next pass the edit; the other device ends with both, nothing
    owed
  - the open note typed into between pieces still goes out in this pass
  - a SyncPass sent between pieces is Accepted, starts nothing, and the
    running pass ends once
  - Background between two pieces ends the pass Cancelled, and the
    flush it runs sends every note once: the rows the pieces sealed and
    the ones they had not reached
  - with 500 owed notes, no step of the pass decodes more than 10 note
    rows (Account::note_rows_decoded), and the open note is decoded by
    none - the count that holds the timing in plain cargo test
keepclone-core, tests/keystroke_over_a_session.rs (#[ignore], release):
  - what a command waits behind a record pass that pushes 500 owed
    notes (and 1,000, printed only): the whole pass, its longest step,
    the number of steps, and the longest step of each kind (a seal
    piece, the gate and request, the ack, a compaction piece); median
    of 3. It prints and does not assert, as the file's rows do
mobile/tool/measure/core_bridge_test.dart (unchanged; release library):
  - the slowest of the keystrokes sent while 500 owed notes are pushed
```

## Task Checklist

1. Check the assumptions below against the tree; a broken one is a log
   line.
2. Baseline: `cargo test` on the untouched tree, and the measurement
   row added first and run on the untouched code, so the before figure
   shows each kind of step (it settles V8's "likely").
3. Write the engine tests; record each red.
4. The engine: Continue, the seal pieces, the compaction pieces, the
   third arm in the sync tests.
5. The account and the application; the application tests, each red
   first.
6. The measurement after; V11 if the ack or the gate is over.
7. The bridge measurement on the release library and an own backend.
8. The docs; the gates.

## Boundaries

```yaml
core/crates/keepclone-core/src/application/messages.rs,
core/bindings/flutter/src/ (api.rs, actor.rs, frb_generated.rs),
mobile/packages/keepclone_core, mobile/lib:
  untouched. A change that needs any of them - a new message, a binding
  regeneration, an actor edit - stops and goes back to the lead
mobile/tool/measure/core_bridge_test.dart:
  run as it is; not edited
the push (push.rs push, send_queued, deliver, push_answered,
  record_ack, delivered, answered_by_pulling):
  one batch, the same rows, the same order, the same refusal handling.
  V11's cost fix may change how record_ack or gate_hold read, never
  what they write
the Sealer (seal.rs kind_for, seal_as, export_of, cut_of,
  superseding_base): unchanged. A piece builds its Sealer as seal_owed
  does: the cursor read in the piece's transaction, the kept copy
  passed in
the open note: no piece decodes its row; the seal reads the kept copy
  (the trap "A tick reads the open note from the kept copy"), and
  compaction still skips it
the exit flush, bootstrap, fold_queued_into_checkpoints,
  reseal_after_pull: one step each, as today (V9)
the order of steps 1-13: unchanged; the pull still drains before the
  first piece; nothing pulls between two pieces
one record pass in flight: a pass between pieces is in flight
  (record_in_flight), record_start refuses a second, the application
  coalesces a SyncPass; record_pushing is true only while the push is
  out
the transfer pass (transfer.rs, application/transfer.rs): untouched
doc/adr/: untouched (V12); doc/architecture/sync-loop.md untouched
no new dependency
```

## Definition of done

Product checks the paths imply, each its own line:

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd core && cargo test --release -p keepclone-core --test keystroke_over_a_session -- --ignored --nocapture --test-threads=1 <the new row's name>
cd core && cargo build --release -p keepclone-flutter --lib --examples
WEB_PORT=<port> BACKEND_PORT=<port> docker compose -p <project> up --build -d
cd mobile && KEEPCLONE_CORE_LIB=../core/target/release/libkeepclone_flutter.so KEEPCLONE_SERVER_URL=<own backend> KEEPCLONE_SECOND_DEVICE=../core/target/release/examples/second_device fvm flutter test tool/measure
cd core && KEEPCLONE_SERVER_URL=<own backend> cargo test -p keepclone-core --test live_sync --test live_convergence --test live_account --test live_session --test live_attachments -- --ignored
```

The two numbers, on the development host, release build:

```yaml
core measurement row, 500 owed notes:
  the longest step, median of 3, under 16.7 ms
bridge, 500 owed notes pushed:
  the slowest keystroke under 16.7 ms, in the median of three runs;
  each run's slowest, median and the pass's own time reported, with
  the host's load (uptime)
```

No device step: V4.

Assumptions about the tree, for the executor to check first:

```yaml
- refetched (pass.rs 420-434) is the one place a sync seals what is
  due; seal_gate_and_push (408-416) and pull_stopped (601-613) are the
  exit flush's only seals
- push_done (pass.rs 438-447) is the one place a pass compacts
- RecordStep is matched in pass.rs, account.rs, and in the sync tests
  record_steps.rs, deletes.rs and attachments.rs only
- the actor spawns every call the session leaves and posts its answer
  behind the envelopes already queued (actor.rs 420-497); it reads no
  field of Call or Arrival
- no command pulls or moves the cursor: between two pieces, the cursor
  a checkpoint names is the one the pass drained to
- an edit to a sealed note sets due_at and leaves exported_version
  alone, so the next pass's delta starts where the piece stopped
- the bridge measurement's pass seals all 500 notes: each was closed,
  which makes it due at once
```

## Risks

```yaml
the ack or the gate is the next long step: record_ack retires 500 rows
  in one transaction, the gate reads 500 records; the measurement row's
  per-kind figures show it. V11 says what to do
more steps, a longer pass: ~100 more steps for 500 notes, each with the
  open notes' refresh and a restate. The measurement prints the whole
  pass before and after; a pass more than half as long again is
  reported, not fixed here
the continue's answer ahead of a keystroke: if the actor ran a ready
  call before the inbox's queued commands, a keystroke would wait for
  several pieces. The held harness cannot see the actor; the bridge's
  slowest keystroke can
one heavy note: a single record whose decode passes 16.7 ms cannot be
  split. application-api.md says so beside the figures; it is not this
  task's case to fix
a pass that never ends: a piece that seals or compacts nothing must
  still take its ids off the list; the cancel and the busy-note tests
  are what show it
```

## Re-score

```yaml
impact: 4                 # unchanged
confidence: 6             # unchanged: the ack's step is unmeasured
ease: 4                   # was 5: a new step kind through engine,
                          # account and application, the compaction
                          # too, and two measurements
ICE: 96
evidence_confidence: 7    # unchanged; the second long step is inferred
ai_confidence: 4          # grounded at 0119513b; V1-V13 are defaults
                          # the lead has not read
```
