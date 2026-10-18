- 2026-10-18 lead: prepared under a lead; ready. The preparer's signal (AddLabel's purge check and Trash's keep-the-first-stamp check read apart from their write and are not documented as deliberate) is not an RFC: nothing can land between the two today, as the plan shows. Fold-in for the executor: a doc comment on each saying why the split is safe, in code the task's tests already touch.

## Execution, 2026-10-18

Executed under a lead, in the agent3 worktree, branch
`test/T106-catch-a-split-read-and-write` cut from main at `488d77c4`
(the plan was prepared against `28dcc0ac`). Branch tip: `d43b7063`.

### Assumptions (plan, Definition of done)

```yaml
Storage::transaction is the only way keepclone-sync begins a transaction:
  held. A grep for transaction(), transaction_with_behavior and BEGIN
  over core/crates finds Storage::transaction, clear_account_data and
  the migration step only; note_index's savepoints nest inside a
  transaction already begun
each of the seven methods begins one transaction on its accepted path:
  held. All eight new tests were green on the first run
Device is Account<FakeServer, ManualClock>:
  held (two_devices.rs:48)
a_note_behind_the_horizon is how a test gets a copy:
  held (two_devices.rs:446). At the account, pass() on the device behind
  and Account::fork_notices give the copy's id; no Application needed
account/notes.rs's test module has an_account and a_note_trashed_eight_days_ago:
  held; the module starts at 1471 at 488d77c4
no binding file names note_rows_decoded or an Account method:
  held. A grep of core/bindings and mobile/lib for note_rows_decoded and
  transactions_begun finds nothing
B176 edits keepclone-storage/src/lib.rs:
  it landed before 488d77c4 (Storage::remove); no conflict
```

### What a reader could not get from the diff

- The base run (488d77c4, `cargo test --no-fail-fast`): 2002 passed, 0
  failed, 63 ignored, over 112 test binaries.
- The mutations were run against `-p keepclone-core --test
  application_checked` (and `--lib` for the two trash walks), each alone
  and reverted with `git restore`. Under each, every pre-existing
  `beside_the_page` test stayed green: that is the gap the task names,
  shown on this tree.
- The unplaced-run mutation reads the run in a `checked_write` before
  the move's on every move, ranked or not, so it turns both move tests
  red, not only the unplaced one.
- One sweep mutation run did not count: the Edit was refused (file
  changed since read, after a `git restore`), so the run tested the
  clean tree and was green. Re-applied after a Read; that run is the one
  recorded.
- `core/doc/slices/storage/storage.md` listed `Storage`'s functions
  without `remove`, `clear_account_data` and `checkpoint`; added with
  `transactions_begun`, since the line was being edited anyway.
- Fold-in (lead): `Account::set_note_label` and
  `Application::trash` now say why reading apart is safe. For Trash the
  argument is twofold (nothing lands in between; one that did would be a
  second concurrent stamp, which the register already merges). For
  AddLabel it rests only on "nothing lands inside a command": the comment
  says a change that lets the command wait has to move both into one
  `checked_write`.
