# F151 log

## Baseline (2026-09-26, branch `feat/F151-park-the-record-pass` at `84607642`)

`main` is `84607642` (F150 landed as `19c23f2d`, `c5f3c8a6`, `b76b8adb`;
T091 on top). Every cargo line ran with the shared target and every
source touched first.

```yaml
cargo fmt --check:                        clean
cargo clippy --all-targets -D warnings:   clean
cargo test --no-fail-fast:                1338 passed, 0 failed, 52 ignored
git diff --diff-filter=M 84607642 -- keepclone-sync/tests/:  empty
grep "fn refresh_after" account.rs:       1 hit (321)
grep "one command (runs )?at a time|a pull only inside|a pull happens
  only inside" (keepclone-core/src, application-api.md):
                                          7 hits: application/notes.rs 115,
                                          116, 158; rows.rs 123; labels.rs
                                          190; application-api.md 172, 203
grep "serialized command API":            1 hit (application/status.rs:199)
grep "need(s) no shared transaction":     4 hits (notes.rs 114, 157;
                                          rows.rs 103; labels.rs 189)
grep TransactionBehavior::Immediate:      nothing
grep RecordPassInFlight (sync/src):       nothing
grep Reply_PassFinished core_sync.dart:   1 hit (14)
codegen, then git status --porcelain core/bindings/flutter mobile/packages:
                                          0 lines
fvm dart format . (mobile):               0 changed (after fvm flutter pub
                                          get in this worktree)
fvm flutter analyze (mobile):             No issues found
fvm flutter test (mobile):                +1602, all passed
cairn context application/status.rs | grep -c "reported after the pass": 1
cairn adr check:                          no findings
cairn arch check:                         10 notices (unused may_depend_on),
                                          no errors
live tests:                               not run at the base (need the
                                          task's own backend; run in D)
```

Every expectation line agrees with the plan's reading of the base; no
gate line contradicts itself.

## Decisions taken before the first edit

```yaml
maintainer (2026-09-26):
  F1: A. DeleteForever, MoveNote (its three-id read after a refusal),
      PurgeLabel and KeepCopyContent read their checks inside the
      closure Storage::transaction runs; Storage::transaction opens
      BEGIN IMMEDIATE for every caller. ADR-0038 r8 stands as written;
      no ADR reasoning changes in this task
lead (2026-09-26), defaults confirmed, open to the maintainer's veto at
  accept:
  D1-D11 as the plan states them (steps as F150's; refresh, strip and
  the view-log renewal in the step that applied the page; refresh_after
  gone; RecordPassInFlight in the engine and a coalesce above it;
  SyncPass answers Accepted, PassEnded::Record, Schedule.pass_in_flight
  with next_pass_at absent meanwhile; Sync now resolves on the next
  status read; Background/GoingAway cancel and then run the exit flush
  held inside the lifecycle command; sign-out drops the application; no
  record-pass budget; Devices, RevokeDevice, AttachmentBytes parked and
  answered when the network answers; stall figures unchanged; a failed
  pass on the sync screen's status line; B157 separate; U016's window)
record edits authorised (lead): delete the activity trap from
  application-api.md and its copy at status.rs; remove ADR-0038's
  built_note status sentences this task makes false. Nothing else
```

## The plan re-read against F150's landed code (84607642)

The plan was written against F150's phase A only. Where F150's code
differs, F150's code wins; the differences, and what they do to the
plan:

```yaml
one_call: F150 landed one call in flight — Application::take_call()
  -> Option<Call>, call_in_flight() -> Option<u64>, and an actor that
  keeps `call: Option<(u64, JoinHandle)>`. F151 has up to a record
  pass, a transfer and any number of parked commands out at once, so
  take_call is asked until it answers none, call_in_flight becomes the
  set of tickets waited on, and the actor keeps a map of tasks by ticket
  (the plan's "answer channels kept by ticket")
deferred_reply: F150's Served trait answers every command from its
  dispatch future. D7's parked commands answer later, so the session
  gains a serve path answering Now(reply) or Later(parked id), and the
  answers of parked commands are taken after each envelope; dispatch
  stays as the driver tests and live tests call, built on the same
  parked path (serve, then its own calls until answered), so the two
  cannot diverge
arrived: F150's Application::arrived returns Vec<CoreEvent> and checks
  the one transfer ticket; it now routes by ticket to the transfer, the
  record pass or a parked command
record_pass_held_in_actor: F150's actor still awaits the record pass
  inside its dispatch (its doc: "a call's bound runs while a record pass
  is held too"); that sentence and the stand-in test built on it change
cancel_placement: F150 cancels the transfer inside Session::closing(),
  after the editors close (B168); the record pass is cancelled beside
  it
passended: PassEnded is { Transfer, Refused, Cancelled }; Record { outcome
  } is added as planned
tickets: one process-wide NEXT_TICKET in application/transfer.rs; the
  record pass and parked commands draw from it
forget_on_start: F150's transfer_start forgets a pass in flight; the
  record plan refuses instead (D3), as the plan says
line_numbers: the plan's line references are to d4517683/fa6d34f6;
  names hold, numbers moved (restate is sync.rs 377-395, send_blob_deletes
  transfer.rs 442-465, download_blob 475-499, the refresh
  account/notes.rs 485-532, move path 719-858). Read by name
b155: Editors::renew and the floor landed; forget_reset_views
  (editor.rs 449-453) renews, as D2 assumes
actor_tests: F150's finding actor_tests_unbounded stands; every actor
  test this task writes or touches is bounded
```

## Phase A handoff (tip `aeb5586c`)

```yaml
green:
  cargo fmt --check, clippy --all-targets -D warnings: clean
  cargo test (whole core): 1344 passed, 0 failed, 52 ignored (+2 unit
    tests in pass.rs, +4 in the new keepclone-sync/tests/record_steps.rs)
  git diff --diff-filter=M 84607642 -- keepclone-sync/tests/: empty
shape:
  pass.rs: RecordPass { Sync, ExitFlush }, RecordStep { Call, Ended },
    RecordPlan on the engine (pass, sealed_at, the Out a call waits on),
    record_start / record_answer / record_cancel / record_in_flight /
    record_pushing / record_step_applied; sync_pass and flush_on_exit
    are one driver over them; a step that does not leave a call out
    drops the plan and empties the log, an error included
  push.rs, fetch.rs, transfer.rs: the stages as step halves (push,
    room_answered, push_answered, delivered, answered_by_pulling;
    refetch, refetch_answered, bootstrap's fetch driven; the blob
    deletes; download_start / download_answer, download_blob their
    driver)
decided_here (me):
  - http.rs's F150 classifier record_answer is renamed record_answer_of,
    since the plan's step API takes record_answer; exchange and
    blob_exchange (no caller left) are gone
  - the exit flush seals its edits as deltas when its own pull or
    refetch stops short, and not when the pull a push's refusals asked
    for does, as the driven code did (Pulling says which)
  - record_step_applied is set by the steps that may change what a
    reader sees (the quarantine retry, a page, the refetch, the account
    records), for the application's once-per-applying-step reprojection
  - the engine-level guard test reads own_sequences, received_records,
    pulled_to_end and pass_moved as a unit test in pass.rs: none of the
    four is observable from outside the crate
```

## Phase B handoff (tip `66695bf6`)

```yaml
green:
  cargo fmt --check, clippy --all-targets -D warnings: clean
  cargo test (whole core): 1369 passed, 0 failed, 52 ignored (+20 in the
    new tests/application_record.rs, +1 fork reset in application_view,
    +1 revocation in application_account, +1 sign-out in session, +2
    actor; the old actor test on a held record pass replaced)
  codegen: regenerated, then run again: no further change
  mobile: format, analyze (app and package) clean; flutter test +1608
    (+6: two bridge-lane tests, one Sync now spinner, three clock)
  shown red: the actor's load-bearing test against a stand-in whose
    SyncPass awaited its call inside serve (the held shape): left None,
    right Some(Accepted) after the 5 s bound; reverted, green
shape:
  application/calls.rs (new): Call, Arrival, Answering { Now, Later },
    serve (the three commands parked), dispatch (serve, then the parked
    command's own calls driven: what tests and live checks call),
    take_call (record, then transfer, then parked), calls_in_flight,
    arrived (routed by ticket), take_answers, refuse_parked
  application/record.rs (new): sync_pass (coalesce, stamp, first step),
    record_arrived, cancel_record, per-step activity and events, the
    ending slot, PassFinished last
  account.rs: record_start / record_answer / record_cancel /
    record_pushing, RecordStepped { next, applied, refreshed },
    bring_open_notes_up per step; refresh_after gone; sync_pass,
    flush_on_exit, bootstrap drivers
  account/devices.rs, attachments.rs, keys.rs, api.rs: request and
    answer halves (devices, revoke, bytes); api::call split into request
    and classify
  session.rs: serve / dispatch / arrived (a parked reply saying signed
    out signs out as a refused command does) / take_answers /
    calls_in_flight; closing() cancels both passes and answers every
    parked command Refused NoAccount
  actor.rs: Served { serve, arrived, take_call, calls_in_flight,
    take_answers }; calls by ticket, reply channels by parked id
decided_here (me):
  - the reply channel of a parked command is kept by a parked id (drawn
    from the process-wide ticket counter), not by command id: Dart mints
    command ids from 1 again after a hot restart, and a revocation's two
    calls carry two tickets under one id
  - a parked command whose account closes under it (sign-out, the
    server's drop) is answered Refused { NoAccount }; the phase it is
    then in answers every command so
  - per step the events are: views (only after a step that applied rows,
    and at the end), NoteChanged, LabelsChanged, NoticeRaised, the
    status, then PassFinished. Notices and labels per step too: a copy
    made by a page is raised in its step, before the pass knows how it
    ends
  - the quarantine retry does not count as applying (it releases nothing
    on almost every pass, and would double an idle tick's reprojection)
  - an open-note refresh that fails in a middle step does not end the
    pass; the first failure is carried and the pass's end answers it
    (Refused) after the engine's own error, as refresh_after did
  - activity: a push out reads Uploading while it is out (as F150's
    upload), and a step whose ack stored rows latches Uploading; a step
    that brought another device's rows latches Downloading. Deviation
    from the plan's "Uploading latched in the step that sends a
    non-empty batch": latching at the send would claim an upload for a
    batch the server then refuses whole, which ADR-0032 §4's rule of work
    and push.rs's own count exclude
  - the Dart seam rides in this commit (as in F150): the regenerated
    Schedule carries a required passInFlight and the shell does not
    compile without it; so plan item 12 (syncPass Accepted, the clock,
    Sync now, the lane) landed here rather than in phase D
existing_tests_changed_by_the_new_behaviour:
  - account_sync a_repair_an_import_leaves_to_an_open_note...: the
    refresh now runs in the page's step, before the seal, so the repair
    goes out in the same pass; the pushes-after-close counter is gone,
    the convergence claim kept
  - account_sync reset tests: the reopen happens in the page's step, so
    the note is broken as the reset writes it (break_note_once_reset,
    new in unreadable_note.rs) rather than once refetched
  - application_sync: a refused pass now reports the Downloading its
    page step earned; the notice its pull made is raised in that step;
    a pulled label merge raises LabelsChanged in the page's step and in
    the step that collapses it (2); positions of StatusChanged read per
    step
```

## Phase C handoff (tip `86224d22`)

```yaml
green:
  cargo fmt --check, clippy --all-targets -D warnings: clean
  cargo test (whole core): 1381 passed, 0 failed, 52 ignored (+1
    storage, +8 tests/application_checked.rs, +3 keepclone-sync
    tests/checked_write.rs)
  shown red: the storage test a_transaction_that_has_only_read_keeps_
    every_other_writer_out, run before lib.rs changed: "the other
    connection wrote: Ok(1)"; green with IMMEDIATE
  greps: "one command (runs )?at a time|a pull only inside" in
    keepclone-core/src: none; "need(s) no shared transaction": none
    (application-api.md and status.rs are the docs commit's)
shape:
  keepclone-storage: Storage::transaction opens
    TransactionBehavior::Immediate, its doc saying why
  keepclone-sync/src/checked.rs (new): Writing (a write's borrow of the
    engine, apart from its storage: records, tombstone, copy_onto_note,
    which write_records, delete_record and write_copy_onto_note now run
    through), CheckedWrite (holds_note, note_meta, note, document,
    notes — the index walked over the open connection, filling as a
    writer's walk does — map, record_ids, notices, write_records,
    delete_record, write_copy_onto_note) and SyncEngine::checked_write
  account: delete_forever -> DeletedForever; move_note -> NoteMove (the
    three ids checked in order first, then Placing: ranks, order, every
    rank written in the one transaction); purge_label -> LabelPurge (the
    trash check moved in from the application; strip_notes a free
    function over the sessions and a reader); keep_copy_content(copy_id)
    -> KeptCopy (notice, both notes' stamps, content, every write)
  application: notes.rs, labels.rs, rows.rs map the four answers;
    first_missing and refused_as_unwritable gone
decided_here (me):
  - one engine entry, checked_write, taking a closure over CheckedWrite;
    an Ok refusal commits an empty transaction, an Err rolls back
  - the checks read the row (holds_note decodes nothing; note_meta and
    note read the kept copy while it describes the row), never the
    session, as F1 says
  - MoveNote's missing-note order is read by holds_note (row present, a
    note, not deleted, with a document) before any decode, which keeps
    today's answer for a neighbour that will not decode (a refusal, not
    NoSuchNote)
  - the account's purge_label now carries the trash check (it was the
    application's): five account-level test arrangements purged a label
    never trashed, and now trash it first (account_sync x3,
    application.rs, live_convergence)
  - refused_in_the_trash (every write into a note) keeps its separate
    read: it is Keep's affordance, not an invariant, and its doc now
    says so; an edit meeting a trash it did not see merges (ADR-0013)
  - the four commands' page-on-either-side tests are green before and
    after this commit: a command is one dispatch and no page can land
    inside it on one writer, which is why F1 is about where the read
    sits (the plan's review question) and not an observable race. The
    red proof of the database's half is the storage test
```

## Phase D handoff (tip `2e0e72f8`)

```yaml
commits:
  80266138 fix(sync): let the measurement's second device wait for its pass
    found by running tool/measure: second_device.rs (a flutter-bindings
    example) still wanted SyncPass to reply PassFinished; phase B missed
    it because nothing but the bridge measurement builds and runs it.
    It now drives the pass as the actor does, until the PassFinished
    naming it
  2e0e72f8 doc(sync): ... (Closes F151)
docs:
  application-api.md: vocabulary (SyncPass Accepted, Schedule's
    pass_in_flight, PassEnded::Record); Why each shape (MoveNote's
    neighbours and its midway error, DeleteForever) argued from the one
    transaction; KeepCopyContent's SD inside one transaction; schedule and
    lifecycle for both passes; events per step; reprojection per step;
    the trap "A record pass's activity is reported after the pass, not
    during it" DELETED, replaced by a plain section "A pass's activity is
    each step's"; "What this module does not own" on serve / parked
    commands / take_call / calls_in_flight / take_answers; tests; the
    session's sign-out cancelling both passes; the record measurement
  status.rs: activity_of's doc no longer argues from a serialized API
  core/doc/architecture.md: the index's list of traps loses the deleted one
  attachments.md: the stall wait's reason is the link, not the core (D8)
  bindings.md: the actor loop's parked commands and their reply channels,
    calls by ticket; the lane's three off-lane commands; the pool-worker
    finding written where the next reader looks
  sync.md, storage.md: (from before the break) the pass as steps, the
    one-in-flight trap, IMMEDIATE
  mobile sync.md: both passes Accepted; Sync now resolves on the flag
  slices: application (calls.rs, record.rs, new tests), sync (pass.rs
    steps, checked.rs)
  ADR-0038 built_note: the two Not-built phrases removed, nothing else
  toolbox.md: the two new measurements named in their rows
  store: U016's "The window" rewritten to the window landed
measurement:
  core, release, first sync (median of 3, ms):
    N=1,000:  two views whole 496 longest 54; no view whole 436 longest 43
    N=10,000: two views whole 9857 longest 162; no view whole 5563
      longest 101; 102 steps
  bridge, release, own backend: 500 owed notes pushed, Accepted 1.7 ms,
    PassFinished 1391 ms; 338 keystrokes while out: median 2.1 ms,
    slowest 390 ms (the seal step); steady 1.6 ms
green:
  cargo fmt --check, clippy -D warnings: clean
  cargo test: 1381 passed, 0 failed, 53 ignored (+1 ignored measurement)
  mobile: format 0 changed, analyze clean, flutter test +1608
  tool/measure (release, own backend): +5, all passed
  live (own backend keepclone-f151 on :8151, maintenance every 2 s):
    live_sync 6, live_account 4, live_convergence 19, live_session 2,
    live_attachments 5: 36 passed, 0 failed; stack torn down with -v.
    The first run without the maintenance override failed only the
    collected-purge test ("no tombstone collected in 60 s"), as sync.md
    says it will
  codegen then git status: no change
  greps: refresh_after, "serialized command API", "need no shared
    transaction", "one command at a time" in core: none; cairn context
    status.rs "reported after the pass": 0; adr check no findings; arch
    check the baseline's 10 notices
deviations:
  - a second_device fix commit before the docs commit (above)
  - one `| tail` used on a grep of the measurement's output, against the
    tool rule; the later runs were read with grep on the file
```
