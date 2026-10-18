# T106 result — each checked command is held to one transaction

Branch `test/T106-catch-a-split-read-and-write` in the agent3 worktree,
cut from main at `488d77c4`. Tip: `d43b7063`.

## Commit

Committed on the branch by the executor, with the lead's permission
(the brief took over the commit and every status change):

```text
test(sync): fail a test when a command splits its check from its write

Each command whose check runs in a checked_write promised one
transaction, but nothing tested it: a test lands a page only before or
after a whole command, so a check read in one transaction and written
in a second left every test green. The storage now counts the
transactions it begins, and each of the seven checked commands is held
to one on the path that writes. AddLabel's purge check and Trash's
stamp check say why reading them apart is safe today.

Closes T106
```

## Summary

`Storage::transaction` counts the transactions it begins. The count is
passed up as `SyncEngine::transactions_begun` and
`Account::transactions_begun`, read by tests only. Eight new tests drive
each checked command on the path that writes and assert the count moved
by exactly one. A split (the check in one `checked_write`, the write in
a second) turns the command's test red. The existing `beside_the_page`
tests stay green under the same split, which is the gap this closes.
No behaviour changes.

Where to look: `tests/application_checked.rs` (last section),
`src/account/notes.rs` (test module), the trap in
`core/doc/architecture/application-api.md`.

## Acceptance Criteria

| Criterion | Evidence | What it showed |
|---|---|---|
| MoveNote's probe (B078) and unplaced run (B085): M11 turns a test red; restored, green | M11 and M-run below; `cargo test -p keepclone-core --test application_checked` after each `git restore` | Both red under each (left 2, right 1); 16 of 16 green restored |
| DeleteForever, PurgeLabel, KeepCopyContent, KeepNote, EmptyTrash, the sweep: mutated the same way, each red | M-delete, M-purge, M-keepcopy, M-keepnote, M-empty, M-sweep below | Each turned only its own test red (left 2, right 1); none was impossible |
| No seam reachable from a shell's command; messages.rs and the Flutter binding unchanged | `git diff --stat 488d77c4 HEAD` | 8 files; none is `application/messages.rs`, `application.rs` or anything under `core/bindings/`. The counter is a field and getters on `Storage`, `SyncEngine` and `Account`; no `Command`, `Reply`, hook, callback or feature |
| The core's docs say why a beside-the-page test cannot see a split, and which test does | trap "A page landed beside a command cannot see a command split in two" in `core/doc/architecture/application-api.md`, under "The tests"; `cairn arch check` | The trap binds `account/notes.rs`, `labels.rs`, `copies.rs`, `tests/application_checked.rs`, `keepclone-sync/src/checked.rs`; `cairn arch check`: no findings |
| clippy and `cargo test` in `core/` clean | the gates below | clean; 2010 passed, 0 failed |

### Mutations, each alone, each reverted

Each is a code change that keeps the command's answer and moves its
write into a second transaction. Run against `-p keepclone-core --test
application_checked`, or `--lib` for the two trash walks.

| Id | Mutation | Red | Stayed green |
|---|---|---|---|
| M11 | `move_note`: the probe of the three ids in one `checked_write`, the placement in a second | `a_move_between_two_ranked_notes_…`, `a_move_beside_a_note_nobody_placed_…` (2 vs 1) | both `beside_the_page` move tests, and the other 12 |
| M-run | `move_note`: `unplaced_run` read in a `checked_write` of its own, handed to the move's `Placing` and ranked there | both move tests (2 vs 1): the run is read before every move, ranked or not | the other 14 |
| M-delete | `delete_forever`: the stamp and quarantine checks in the `checked_write`, the tombstone through `SyncEngine::delete_record` after it | `a_delete_forever_begins_one_transaction` (2 vs 1) | both `beside_the_page` delete tests, the other 13 |
| M-purge | `purge_label`: the label's state resolved in one `checked_write`, the purge and strip in a second | `a_purge_of_a_trashed_label_…` (2 vs 1) | both `beside_the_page` purge tests, the other 13 |
| M-keepcopy | `keep_copy_content`: notice and both notes checked in one, the keep written in a second | `keeping_a_copys_content_…` (2 vs 1) | both `beside_the_page` keep-copy tests, the other 13 |
| M-keepnote | `keep_note`: the same checks in one, the copy's trash and the notice's end in a second | `keeping_the_note_over_its_copy_…` (2 vs 1) | both `beside_the_page` keep-note tests, the other 13 |
| M-empty | `empty_trash`: the walk picks the notes in one, the tombstones in a second | `an_empty_trash_that_deletes_a_note_…` (2 vs 1) | the other 46 unit tests |
| M-sweep | `sweep_trash`: the walk picks the due notes in one, the tombstones in a second | `a_sweep_that_deletes_a_due_note_…` (2 vs 1) | `a_note_past_its_seven_days_is_swept` and the other 45 |

The new tests cannot run on the base: `transactions_begun` does not
exist there. That each one can fail is what the table shows.

## Changes

| File | What it now does |
|---|---|
| `core/crates/keepclone-storage/src/lib.rs` | `Storage` keeps `transactions_begun`, incremented by `transaction` before `work` runs, so a rolled-back one counts; a getter says what is and is not counted |
| `core/crates/keepclone-sync/src/engine.rs` | `SyncEngine::transactions_begun`, beside `note_rows_decoded` |
| `core/crates/keepclone-core/src/account.rs` | `Account::transactions_begun`, beside `note_rows_decoded`; "not a message" |
| `core/crates/keepclone-core/tests/application_checked.rs` | header names the gap and where it is closed; a last section: the `counted` helper and six tests (two moves, Delete forever, purge, keep the copy's content, keep the note) |
| `core/crates/keepclone-core/src/account/notes.rs` | two unit tests (sweep, Empty trash); fold-in: `set_note_label`'s doc says why the purge check read apart is safe today, and what a change that lets the command wait has to do |
| `core/crates/keepclone-core/src/application/notes.rs` | fold-in: `trash`'s doc says why the stamp read apart is safe |
| `core/doc/architecture/application-api.md` | the trap; the counter named beside `note_rows_decoded`; the tests table row for `application_checked.rs` |
| `core/doc/slices/storage/storage.md` | the `src/lib.rs` line lists `Storage`'s functions, `transactions_begun` among them |

## Tests

```yaml
cd core && cargo fmt --check:                         clean
cd core && cargo clippy --all-targets -- -D warnings: clean
cd core && cargo test --no-fail-fast:
  base 488d77c4: 2002 passed, 0 failed, 63 ignored, 112 binaries
  tip d43b7063:  2010 passed, 0 failed, 63 ignored, 112 binaries
cd core && cargo build --target wasm32-unknown-unknown -p keepclone-wasm:
  finished; this machine has the clang it needs
cairn arch check: no findings
by hand or on a device: nothing; the plan names no such check
```

## Documentation

- Added: the trap above, under "The tests" in `application-api.md`. It
  says what the count does not see: a check read from memory (an open
  note's session, the engine's kept copy) before the `checked_write`,
  and `Storage::get`/`set` on `meta`, which run outside a transaction.
- Left alone: ADR-0038, which already states the rule. `checked.rs`'s
  module doc (Boundaries).

## Steps the lead's brief took over

- The status changes: no `roady task start` or `review` was run. The
  task was `in-progress` already; the lead sets `review`.
- The commit: made on the task branch, with the lead's permission. The
  log and this result are committed in the store, limited to the task's
  directory.

## Follow-up

- Fold-in, in one line: AddLabel's purge check and Trash's stamp check
  now say in their doc comments why reading apart is safe (lead's
  fold-in).
- Noticed: AddLabel's safety rests only on "a command runs to its end
  before a page lands". ADR-0038 says no guarantee may rest on "one
  command at a time". The comment says so and names the fix. Whether
  that needs a task is the lead's call.
- Risk from the plan, kept: a check read from memory before the
  `checked_write` leaves the count at one. No test here catches it.
