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

## Review round 1

- 2026-10-09 reviewer, fresh context, own worktree detached at `0166a47b` (base `e5e25a1f`). Exit: accept.
- Scope: `git diff e5e25a1f..0166a47b` touches four files: the test file, doc comments only in `account/labels.rs` and `application/labels.rs`, and `application-api.md`'s labels section only (hunks at :2020, :2053, :2105; the transfer and status sections untouched). No function body changed; `messages.rs`, bindings, migrations, `mobile/` untouched.
- The rule is what the code does: `Labels::rename` (document crate, :206-224) refuses blank, purged and another's name, then writes `active(name)` under the id whatever its state; `Labels::create` (:181-198) writes `active(name as typed)` under the trashed match's id. The wrong "comes back under what it was called" is on the base at three places and on the tip at none (`git grep`); the table, paragraph and four doc comments now agree with the code.
- Trap at `application-api.md:2108`: heading states the claim, binds the document crate's and the application's `labels.rs`; `cairn context` lists it for both. No history narration. Keep claim correct: Keep has no label trash and deleting a label takes it off every note; the doc says so and calls the label trash ADR-0018's.
- Mutations, each run and discarded (`T074-review-m*.txt` in the scratchpad):
  - M1 `Labels::rename` keeps a trashed entry trashed: R1 fails, "out of the trash".
  - M2 `on_label` without its `no_such_label` check: the new purged-id test fails on the replies (`Done` for `NoSuchLabel`), and the never-known-id test too.
  - M3a `on_label` runs the edit after refusing: every label test passes, as nothing is written.
  - M3b M3a plus `Labels::restore` clearing a purged id's marker: the purged-id test fails on the row count alone, left 3, right 2.
  - Probe: M3a plus `Labels::trash` writing `purged` over a purged entry: every test passes. The executor's judgement holds: `MapRecord::set` of the value already held writes nothing, and `merge_edit` stores nothing it did not apply.
- Gates: `cargo fmt --check` clean; clippy clean; `cargo test --no-fail-fast` 1622 passed, 0 failed, 57 ignored; `cairn adr check`, `cairn arch check` no findings; the three awk lines print nothing.
- Noticed item (refused rename handed on as a cutting write): a nit, not filed. `edit_labels` does pass the record with `Write::RemovesAName`, but the engine marks a cut only for a record the merge changed (`keepclone-sync/src/checked.rs:72`), and `merge_edit` answers unchanged when the import applied nothing (`engine.rs:1347`). A refused rename costs one read and merge of the labels record; no cut, no schedule, no row.
- 2026-10-09 lead: review round 1, exit accept, 0 findings, no signal; the reviewer ran every probe. Tip 0166a47b on e5e25a1f (current main); the executor and the reviewer each ran the gate (1622 passed, 0 failed, 57 ignored).
