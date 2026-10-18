# T106 result — each checked command is held to one transaction

Branch `test/T106-catch-a-split-read-and-write` in the agent3 worktree,
cut from main at `488d77c4`. Tip: `be80bd89`, two commits.

## Commit

Committed on the branch by the executor, with the lead's permission
(the brief took over the commit and every status change):

```text
d43b7063 test(sync): fail a test when a command splits its check from its write

Each command whose check runs in a checked_write promised one
transaction, but nothing tested it: a test lands a page only before or
after a whole command, so a check read in one transaction and written
in a second left every test green. The storage now counts the
transactions it begins, and each of the seven checked commands is held
to one on the path that writes. AddLabel's purge check and Trash's
stamp check say why reading them apart is safe today.

Closes T106

be80bd89 test(sync): hold a move between twins to one transaction too

MoveNote writes on three paths and the tests drove two: a split on
the path where the neighbours do not ascend, which reads every note's
rank, left every test green. The trap now names each path and what the
count cannot see. AddLabel's comment no longer argues from command
order, which ADR-0038 r8 rules out; T119 is the fix. Review round 1
of T106.
```

The first commit's body still says AddLabel's check is "safe today";
the second commit's code and comment are what holds. The branch carries
one `Closes T106` footer.

## Summary

`Storage::transaction` counts the transactions it begins. The count is
passed up as `SyncEngine::transactions_begun` and
`Account::transactions_begun`, read by tests only. Nine new tests drive
each writing path of the seven checked commands (three for `MoveNote`)
and assert the count moved by exactly one. A split (the check in one
`checked_write`, the write in a second) turns that path's test red. The
existing `beside_the_page` tests stay green under the same split, which
is the gap this closes. No behaviour changes.

Where to look: `tests/application_checked.rs` (last section),
`src/account/notes.rs` (test module), the trap in
`core/doc/architecture/application-api.md`.

## Acceptance Criteria

| Criterion | Evidence | What it showed |
|---|---|---|
| MoveNote's probe (B078) and unplaced run (B085): M11 turns a test red; restored, green | M11, M-run and M-tie below; `cargo test -p keepclone-core --test application_checked` after each `git restore` | M11 and M-run: the ranked and unplaced move tests red (left 2, right 1). M-tie: only the twins test red. 17 of 17 green restored |
| DeleteForever, PurgeLabel, KeepCopyContent, KeepNote, EmptyTrash, the sweep: mutated the same way, each red | M-delete, M-purge, M-keepcopy, M-keepnote, M-empty, M-sweep below | Each turned only its own test red (left 2, right 1); none was impossible |
| No seam reachable from a shell's command; messages.rs and the Flutter binding unchanged | `git diff --stat 488d77c4 be80bd89` | 8 files; none is `application/messages.rs`, `application.rs` or anything under `core/bindings/`. The counter is a field and getters on `Storage`, `SyncEngine` and `Account`; no `Command`, `Reply`, hook, callback or feature |
| The core's docs say why a beside-the-page test cannot see a split, and which test does | trap "A page landed beside a command cannot see a command split in two" in `core/doc/architecture/application-api.md`, under "The tests"; `cairn arch check` | The trap names each test, `MoveNote`'s three paths, and what the count cannot see; it binds `account/notes.rs`, `labels.rs`, `copies.rs`, `tests/application_checked.rs`, `keepclone-sync/src/checked.rs`; `cairn arch check`: no findings |
| clippy and `cargo test` in `core/` clean | the gates below | clean; 2011 passed, 0 failed |

### Mutations, each alone, each reverted

Each is a code change that keeps the command's answer and moves its
write into a second transaction. Run against `-p keepclone-core --test
application_checked`, or `--lib` for the two trash walks. The first
eight ran before the twins test existed (16 tests in the file); M-tie
ran with it (17).

| Id | Mutation | Red | Stayed green |
|---|---|---|---|
| M11 | `move_note`: the probe of the three ids in one `checked_write`, the placement in a second | `a_move_between_two_ranked_notes_…`, `a_move_beside_a_note_nobody_placed_…` (2 vs 1) | both `beside_the_page` move tests, and the other 12 |
| M-run | `move_note`: `unplaced_run` read in a `checked_write` of its own, handed to the move's `Placing` and ranked there | both of those move tests (2 vs 1): the run is read before every move, ranked or not | the other 14 |
| M-tie | `move_note` (the reviewer's split): probe and both neighbours' ranks in one `checked_write`; where `previous` is ranked and the neighbours do not ascend, `move_after` runs in a second with `previous`'s rank. The other two paths still run whole in the first | `a_move_between_twins_begins_one_transaction` only (2 vs 1) | the other 16, both other move tests and both `beside_the_page` move tests among them |
| M-delete | `delete_forever`: the stamp and quarantine checks in the `checked_write`, the tombstone through `SyncEngine::delete_record` after it | `a_delete_forever_begins_one_transaction` (2 vs 1) | both `beside_the_page` delete tests, the other 13 |
| M-purge | `purge_label`: the label's state resolved in one `checked_write`, the purge and strip in a second | `a_purge_of_a_trashed_label_…` (2 vs 1) | both `beside_the_page` purge tests, the other 13 |
| M-keepcopy | `keep_copy_content`: notice and both notes checked in one, the keep written in a second | `keeping_a_copys_content_…` (2 vs 1) | both `beside_the_page` keep-copy tests, the other 13 |
| M-keepnote | `keep_note`: the same checks in one, the copy's trash and the notice's end in a second | `keeping_the_note_over_its_copy_…` (2 vs 1) | both `beside_the_page` keep-note tests, the other 13 |
| M-empty | `empty_trash`: the walk picks the notes in one, the tombstones in a second | `an_empty_trash_that_deletes_a_note_…` (2 vs 1) | the other 46 unit tests |
| M-sweep | `sweep_trash`: the walk picks the due notes in one, the tombstones in a second | `a_sweep_that_deletes_a_due_note_…` (2 vs 1) | `a_note_past_its_seven_days_is_swept` and the other 45 |

M-tie's output: `test a_move_between_twins_begins_one_transaction ...
FAILED`, `left: 2, right: 1`, `test result: FAILED. 16 passed; 1
failed`.

The new tests cannot run on the base: `transactions_begun` does not
exist there. That each one can fail is what the table shows.

## Changes

| File | What it now does |
|---|---|
| `core/crates/keepclone-storage/src/lib.rs` | `Storage` keeps `transactions_begun`, incremented by `transaction` before `work` runs, so a rolled-back one counts; a getter says what is and is not counted |
| `core/crates/keepclone-sync/src/engine.rs` | `SyncEngine::transactions_begun`, beside `note_rows_decoded` |
| `core/crates/keepclone-core/src/account.rs` | `Account::transactions_begun`, beside `note_rows_decoded`; "not a message" |
| `core/crates/keepclone-core/tests/application_checked.rs` | header names the gap and where it is closed; a last section: the `counted` helper and seven tests (three moves: ranked, beside a note nobody placed, between twins; Delete forever; purge; keep the copy's content; keep the note) |
| `core/crates/keepclone-core/src/account/notes.rs` | two unit tests (sweep, Empty trash); `set_note_label`'s doc says the purge check reads apart from the write, that ADR-0038 r8 asks for one transaction, and that T119 does it |
| `core/crates/keepclone-core/src/application/notes.rs` | fold-in: `trash`'s doc says why the stamp read apart is safe |
| `core/doc/architecture/application-api.md` | the trap; the counter named beside `note_rows_decoded`; the tests table row for `application_checked.rs` |
| `core/doc/slices/storage/storage.md` | the `src/lib.rs` line lists `Storage`'s functions, `transactions_begun` among them |

## Tests

```yaml
cd core && cargo fmt --check:                         clean
cd core && cargo clippy --all-targets -- -D warnings: clean
cd core && cargo test --no-fail-fast:
  base 488d77c4: 2002 passed, 0 failed, 63 ignored, 112 binaries
  tip be80bd89:  2011 passed, 0 failed, 63 ignored, 112 binaries
cd core && cargo build --target wasm32-unknown-unknown -p keepclone-wasm:
  finished at d43b7063; round 1 changed only a test, two doc comments
  and a doc, and was not rebuilt for wasm
cairn arch check: no findings
by hand or on a device: nothing; the plan names no such check
```

## Documentation

- Added: the trap above, under "The tests" in `application-api.md`. It
  names `MoveNote`'s three writing paths and says a path no test drives
  is not seen. It says what the count does not see: a check read from an
  open note's session before the `checked_write`, a write that goes only
  into open notes' sessions, and `Storage::get`/`set` on `meta`, which
  run outside a transaction.
- Left alone: ADR-0038, which already states the rule. `checked.rs`'s
  module doc (Boundaries).

## Steps the lead's brief took over

- The status changes: no `roady task start` or `review` was run. The
  task was `in-progress` already; the lead sets `review`.
- The commit: made on the task branch, with the lead's permission. The
  log and this result are committed in the store, limited to the task's
  directory.

## Follow-up

- Fold-in, in one line: Trash's stamp check says in its doc comment why
  reading apart is safe (lead's fold-in).
- AddLabel's purge check reads apart from its write, against ADR-0038
  r8: filed by the lead as T119. Its doc comment names it.
- Risk from the plan, kept: a check read from an open note's session
  before the `checked_write` leaves the count at one. No test here
  catches it.

Tip after the rebase onto 90cdd41f: 79e74218 (the same two commits; suites rerun green by the lead).
