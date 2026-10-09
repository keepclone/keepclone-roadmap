- 2026-10-09 lead: readied after reading the veto table, Boundaries and Definition of done. V1 to V6 are the lead's defaults, not reviewed; V1 documents the rename rule as the code has it. Host only; runs now on the idle target; whichever of T074 and B149 lands second rebases (application-api.md, other sections).
- 2026-10-09 lead (brief to the executor): V1 to V6 stand as written. Boundaries as the plan draws them: no behaviour change (a test that fails on today's code is a finding for the lead), `messages.rs` untouched, no binding, migration, message or mobile change. The lead took over: the status commands, `roady task review`, and the commit (permission passed for the task branch only).

## Execution

- Branch `doc/T074-how-a-trashed-label-comes-back`, cut from main's tip `e5e25a1f` (detached, then switched), as the lead asked.
- Assumptions at `e5e25a1f`:
  - `Labels::rename` writes `active(name)` whatever the entry's state, refusing blank, purged and another's name: held (document crate `account/labels.rs`, `rename`).
  - `Labels::resolve` answers `None` for a purged id and `on_label` refuses through `no_such_label` first: held.
  - No test renames a trashed label or sends Trash/Restore/Rename with a purged id: held for the commands. The document crate's `nothing_writes_a_label_back_under_a_purged_id` already calls `Labels::rename`, `restore` and `trash` on a purged id; nothing at the command layer did.
  - The API doc has no RenameLabel row for a trashed label and says "comes back under what it was called": held (`git grep` on `e5e25a1f`).
  - The Android labels screen offers no rename on a deleted row: held (`DeletedLabelRow` has no rename action).
- The plan's Risks say "a purged entry written again as purged" is a write every list misses. It is no write at all: a mutation that rewrites the purged entry on a refused Trash (M2 below) left the account's rows unchanged, so that mutation cannot show the rows check fails. Neither did a mutation that sent a refused rename to the account (M3): a rename the document crate refuses writes nothing either. A mutation that clears the purge marker (M4) is a real write every list misses, and the rows check fails on it. The test's comment names that case.
- The account's `trash_label` comment said the same "comes back under it"; corrected with the other three (same file as the plan's `rename_label`). The account's `rename_label` comment also did not name a purged label among the `false` answers; added.
- The `:315` PurgeLabel row was left alone: it says "as for TrashLabel and RestoreLabel", which stays true, and the labels table now says the same for RenameLabel.
- Mutations (each reverted, `git status` showed only the task's files after):
  - M1: `Labels::rename` keeps a trashed entry trashed under the new name. R1 fails: "out of the trash".
  - M2: `on_label` runs the edit after refusing, and `Labels::trash` rewrites a purged entry as purged. Every test passes: no write happens.
  - M3: `rename_label` skips the `no_such_label` check. Every test passes: the reply is still `NoSuchLabel` and nothing is written.
  - M4: `on_label` runs the edit after refusing, and `Labels::restore` clears the purge marker of a purged id. P2 fails on the rows only: "and nothing was written", left 3, right 2.
  - M5: `on_label` without the `no_such_label` check. P1 fails (`Done` for `NoSuchLabel`), as does the existing never-known-id test.
- The new tests use random ids but no claim depends on their values or order (one label, one note each), so they were not run 20 times.
- Gates on the tree committed as `0166a47b`: fmt and clippy clean; `cargo test --no-fail-fast` 1622 passed, 0 failed, 57 ignored (main 1620/57); `cairn arch check`, `cairn adr check` no findings; the model gate's three awk lines print nothing; `cairn context` lists the new trap for both bound files.
- Committed on the task branch under the lead's permission: `20acc53a` (tests), `0166a47b` (doc and comments, `Closes T074`). The log and result are left uncommitted in the store, as the lead asked.
