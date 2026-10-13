# Result: T096

## Commit

`d2707d78` on `test/T096-smooth-typing-while-offline-edits-go-out`,
on top of `d7080225`. Committed by the executor under the lead's
permission; the store is the lead's to commit.

```text
fix(sync): keep typing smooth while a large offline backlog is sealed

A sync sealed every owed note in one step and compacted them all in
the step that took the ack, so with 500 notes written offline a
keystroke waited up to 390 ms behind the pass. The seal and the
compaction now run ten notes a step, with a call that sends nothing
between two pieces, so a keystroke waits for one piece. The push stays
one batch; its gate and ack no longer read documents or envelopes they
do not need.

Closes T096
```

Steps of the skill the lead's brief took over: `roady task start` and
`roady task review` were not run, and the store is not committed.

## Summary

- The engine: `RecordStep::Continue` and `SyncEngine::record_continue`.
  A sync's seal (step 8) and compaction (step 12) run in pieces of
  `RECORDS_PER_STEP` = 10 records or `STEP_BUDGET_MILLIS` = 8 ms on the
  engine's clock, always at least one record. The ids are read once as
  each starts; each piece re-reads each record in its own transaction
  (V6). Between two pieces the pass is parked and in flight; a call's
  answer or a continue out of turn is refused and changes nothing.
- The account and the application: `RecordNext::Continue`,
  `Account::record_continue`; the application parks a continue on a
  call that answers when polled (`calls.rs`, `continue_call`), so its
  turn queues behind the commands already waiting. `Call` and
  `Arrival` keep their public shape; nothing in messages.rs, the
  binding or mobile/ changed.
- V11: the ack's `retire` reads and writes the delivery columns only,
  the gate reads holds and `newest_min_write` only, and the loops use
  cached statements.

Piece numbers used: 10 records, 8 ms, as planned (V2); not lowered.

## The bound, and what is left on a file (V14)

The core's longest step and the bridge's slowest keystroke are under
the old figures by ten times. In memory every step is under a frame.
On a file two or three steps are 15-35 ms: a commit crossing SQLite's
1,000-page automatic checkpoint, and the pass's last step emptying the
log. Raised as a signal; the lead decided (V14, open to the
maintainer's veto) that the bound covers the pass's own work and filed
the file's remainder as `B232`, no milestone.

## Acceptance Criteria

| Criterion | Evidence | Shown |
| --- | --- | --- |
| 500 owed notes: no step's own work > 16.7 ms, release, host, in memory; the file figure recorded with its cause; every note on the server and compacted by the end | `what_a_command_waits_behind_a_push_of_owed_notes`, below; `record_steps.rs` and `application_record.rs` tests below | **Met under V14**: in memory longest 11 ms (load 2.5), 13 ms after the rebase (load 8). On a file 31 / 35 ms, the excess SQLite's checkpoint, `B232`. Before: 305 ms. Every note on the server once, compaction finished: tests below |
| Bridge: slowest keystroke while 500 owed notes are pushed, recorded with its cause | `tool/measure`, three runs, below | **Met under V14**: median of three 30 ms (load 4-7), 36.5 ms after the rebase (load 8-9); the excess over a frame is the notes file's checkpoint, `B232`. Before: 390 ms |
| A keystroke while sealing is answered before the next piece; edited before its piece goes out with the edit; after its piece goes out as packed, the edit next pass | `application_record.rs`: `a_keystroke_while_a_pieces_turn_is_held_is_answered_and_the_piece_waits`, `a_note_edited_between_two_pieces_before_its_own_goes_out_with_the_edit`, `a_note_edited_after_its_piece_goes_out_as_packed_and_the_edit_next`, `the_open_note_typed_into_between_two_pieces_goes_out_in_this_pass` | pass; each turned red by a mutation (below) |
| A pass whose seal and compaction fit one piece takes the same steps | `record_steps.rs`: `a_sync_whose_seal_and_compaction_each_fit_a_piece_takes_no_continue` (10 records: steps Start, Answer, Answer; calls pull then push) | pass; red with a piece of 9 |
| pass.rs step list and sync.md say how 8 and 12 are bounded; application-api.md figures, the slowest-keystroke sentence, what still grows | pass.rs module doc; sync.md "The pass" table and "A step may also end with no call"; application-api.md figures, "What is left over a frame is the write-ahead log, not the pass", "What still grows with the backlog" | done |
| Core gate clean | `cargo fmt --check`, `cargo clippy --all-targets -- -D warnings`, `cargo test` | clean, after the rebase too |

### The two figures

```yaml
core, 500 owed notes, one open, release, median of 3, ms:
  before (c5a6880a, one step):   whole 542, longest 305 (the ack and
                                 the whole compaction), the seal 229
  after, on a file (load 2.5):   whole 646, longest 31, steps 101;
    seal piece 19, step sending the push 7.6, ack's step 31,
    compaction piece 27
  after, in memory (load 2.5):   longest 11; seal piece 4.6, sending
    6.9, ack's step 11, compaction piece 8.2
  after the rebase (load 8.2):   file longest 35, memory 13
  1,000 notes (printed only):    file longest 31-48, memory 16-17
bridge, 500 owed notes, release library, own backend:
  before (application-api.md):   slowest 390 ms, median 2.1
  after, load 6.6 / 5.5 / 4.5:   slowest 29.8 / 39.7 / 26.9 ms,
    median 2.3 / 2.2 / 1.6 ms, PassFinished 1741 / 1343 / 1110 ms
  after the rebase, load 9.5 / 8.8 / 8.0: slowest 37.1 / 36.5 / 34.8,
    median 3.3 / 1.8 / 3.4 ms, PassFinished 1680 / 1281 / 2253 ms
```

### Mutations (each run, each red, each reverted)

```yaml
piece count ignored (taken >= usize::MAX):  5 record_steps tests red
piece clock ignored:                         a_piece_ends_once_its_time_is_up... red
no record guaranteed per piece:              same test: "did not end in 500 steps"
later compaction pieces dropped:             a_push_of_more_than_a_piece... red
  (and with the compaction never parked: the same test, other assert)
piece of 9:                                  ..._each_fit_a_piece_takes_no_continue red
a stray answer drops the pass:               between_two_pieces_the_pass_is_in_flight... red
a stray continue drops the pass:             same test red
a piece seals without re-checking:           a_note_deleted_between_two_pieces... red
a cancel between pieces keeps the pass:      a_sync_cancelled_between_two_pieces... red
the account takes every piece at once (V5's rejected shape):
  8 new application_record tests red, the 500-note count included
  ("a step before the push decoded 500")
a piece seals only what was due when the pass began (V6's rejected
  filter):                                   edited-before, keystroke and
                                             open-note tests red
the last piece sweeps up edits made meanwhile: edited-after test red
  (2 rows in this pass)
no SyncPass coalescing:                      a_sync_pass_sent_between_two_pieces... red
leaving does not cancel the engine's pass:   both new leaving tests red
a piece decodes the open note (kept: None):  three existing tick tests red
  (account_sync, application_index, application_sync), which now run
  through the pieces: the open note's claim is held there
```

## Changes

```yaml
keepclone-sync/src/pass.rs:   RecordStep::Continue, record_continue,
  RECORDS_PER_STEP, STEP_BUDGET_MILLIS, Piece, Waits and Pieces on the
  plan, refetched and push_done in pieces, drive; the module doc
keepclone-sync/src/seal.rs:   Sealing and seal_piece; the gate's lean
  reads
keepclone-sync/src/compact.rs: compact_piece over given ids
keepclone-sync/src/store.rs:  id-only reads of the owed, cutting and
  compactable records; Delivery reads and writes; outbox_holds,
  newest_min_write; cached statements on the ack's and gate's loops
keepclone-sync/src/apply.rs:  retire without the document (V11)
keepclone-sync/src/error.rs:  the two in-flight errors' texts
keepclone-sync/src/lib.rs:    the two constants exported
keepclone-core/src/account.rs: RecordNext::Continue, record_continue,
  drive
keepclone-core/src/application/record.rs, calls.rs: the continue's
  call and its routing
tests: record_steps.rs (7 new), application_record.rs (8 new),
  keystroke_over_a_session.rs (the measurement row), deletes.rs and
  attachments.rs (the third arm)
```

Outside the plan's file list: `apply.rs` (`retire`, the ack's write;
same values, V11) and `error.rs` (texts said "waiting on a call").

## Tests

```yaml
cargo fmt --check:                         clean
cargo clippy --all-targets -D warnings:    clean
cargo test (no-fail-fast):                 at c5a6880a 1889 passed;
  after 1904 passed; after the rebase 1911 passed, 0 failed, 62 ignored
measurement row, release:                  above
cargo build --release keepclone-flutter:   ok
own stack (-p keepclone-t096, 8096/9096):  up, down -v at the end
tool/measure (three runs, twice):          5 passed each run
live_sync, live_convergence, live_account, live_session,
live_attachments:                          37 passed, after the rebase
  too; the collected-purge test needs the maintenance compose file
  sync.md describes, without it it fails waiting (environment)
```

## Documentation

- `core/doc/architecture/sync.md`: steps 8 and 12; "A step may also
  end with no call" (pieces, V6, V7, what stays one step).
- `core/doc/architecture/application-api.md`: the record pass's
  steps, the new figures, the write-ahead log paragraph, what still
  grows; the calls paragraph names the continue.
- `core/doc/architecture/bindings.md`: the continue's arrival queues
  behind keystrokes.
- `doc/toolbox.md`: the measurement row.
- No ADR edit (V12).

## Follow-up

- `B232` (no milestone): keep a keystroke from stalling while the
  notes file absorbs a big push — SQLite's checkpoint, the 15-35 ms
  left on a file (V14).

## Noticed

- `SyncEngine::owes_edits` reads every owed record whole to answer a
  yes or no; the status reads it after every step once nothing is
  queued.
