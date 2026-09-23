# Log — B093

## Baseline and seams at fcc6aa4

- The plan's line references still hold at fcc6aa4: `refresh_open_notes`
  at `account/notes.rs:419`, `refresh_after` at `account.rs:315`,
  `take_reset_records` at `engine.rs:704`. B091 and B075/B076 left the
  refresh path alone.
- B092 (review, `fix/B092-mark-open-notes-a-refused-transfer-moved`)
  touches `account.rs` (a `last_transfer_moved` method, a
  `TransferMoved` type and its `From`) and `application-api.md` (the
  `AttachmentsArrived` row and a new paragraph after "A pass or flush
  refused…"'s neighbour). No hunk of it overlaps this task's: the seam
  is only textual proximity in `account.rs` (struct fields vs. methods
  after `seconds()`) and in `application-api.md` (this task rewraps the
  "A pass or flush refused after its pull…" paragraph; B092 inserts the
  transfer paragraph two paragraphs further down). Expect a clean
  three-way merge either way round.
- Baseline gate (`cargo fmt --check`, `clippy -D warnings`, `cargo test`)
  green before the first edit, on the agent2 shared target as instructed
  rather than the plan's `keepclone/core/target`.

## Plan corrections

- The stored type column is `sync_records.type`, not `record_type` as
  the plan's test-support note says; the flip writes `type`.
- "A trigger the pull's own write fires for a reset note": the write
  chosen is the refetch clearing `refetch_due` (1 → 0), the last write a
  pass makes to a reset note. An earlier flip would make the refetch or
  the pull fail instead of the refresh. With it the engine's pass
  answers `Ok` and the refresh's `TypeMismatch` is the pass's answer,
  which test 3's mutation confirms (swallowing it turns the test red).
- The test support is `tests/support/unreadable_note.rs`, a file beside
  `support/mod.rs` declared by `account_sync.rs` alone (the pattern
  `two_devices.rs` set). The file location is the engine support's
  `temporary_location`, which `account_sync.rs` already reaches.
- The scenario needs no edit on the laptop for a reset: the phone's
  checkpoint cut after an edit the laptop never pulled resets both notes
  with no copy made.

## Mutations (each turns its test red; the unmutated code is green)

| # | mutation | red |
|---|---|---|
| 1 | `answered?` in the loop | tests 1, 2, 5 |
| 2 | clear the kept resets after the loop | test 2 |
| 3 | answer `Ok(())` whatever failed | test 3 |
| 4 | `contains` for `remove` when a reset is applied | tests 2, 4, 5 |
| 5 | `close_note` leaves the kept reset | test 5 |

## Store

`status: in-progress` was not set by hand: the edit to `00-meta.yml`
was refused by the session's permission layer as a write to a shared
resource, and `roady task review` was left to the lead as instructed.

## Review

Branch `review/B093`, f5637ef rebased onto 947ddda (B092 landed
between), squashed to one commit: 9591914.

### Seams

- The rebase was clean. B092's `last_transfer_moved`/`TransferMoved`
  sit after `seconds()` in `account.rs`, away from the new field and
  `refresh_after`'s doc; its transfer paragraph in `application-api.md`
  follows the rewrapped "A pass or flush refused…" one untouched.
- B092's marks (`mark_open_notes_naming`, the transfer's `Err` arm in
  `application/sync.rs`) read `open_notes` only and neither drain nor
  consult `unapplied_resets`: a session whose reset is kept is still
  marked when it names a moved picture, which only redraws it.
- B089's rule holds: `refresh_after` refreshes on either answer of the
  engine, so a failed pass's resets reach `unapplied_resets` too; its
  error order and the strip's `and_then` are unchanged.

### Gate

`cargo fmt --check`, `clippy --all-targets -D warnings`, `cargo test`
(1014 passed, 0 failed) on the agent2 target, sources touched first;
nothing under `core/bindings/flutter` or `mobile/packages`. The reset
tests ran ten times each, green every run. The second connection cannot
race the account's: both are driven from the test's one thread, in
turn; the trigger runs inside the account's own write; WAL and
rusqlite's 5 s busy timeout would absorb a contention there is none of.

### Mutations (run by the reviewer)

| # | mutation | red |
|---|---|---|
| 1 | `?` back in the loop | tests 1, 2, 5 |
| 2 | clear the kept resets after the loop | test 2 |
| 3 | answer `Ok(())` whatever failed | test 3 |
| 4 | `contains` for `remove` | tests 2, 4, 5 |
| 5 | `close_note` leaves the kept reset | test 5 |
| 6 | drop the `retain` after the loop | none, before the review's test |

### Changes

- Mutation 6 was a gap: the engine records a reset for every note a
  fork resets, open or not (`apply.rs`, `NoteBehindHorizon`), so
  without the `retain` a closed note's reset would sit in the set and
  name the note reset on the first refresh after it is opened, dropping
  counts the editor drew on the very document it read. Added
  `a_note_a_pull_reset_while_it_was_closed_opens_as_it_is_stored`; red
  under mutation 6, green otherwise.
- `refresh_open_notes`'s doc says why the `retain` is there.
- `StoredRows::break_note` had no caller; removed with the module's
  `allow(dead_code)`.
