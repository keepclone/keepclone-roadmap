- 2026-10-09 lead: readied after reading the veto table, Boundaries and Definition of done. V1 to V8 are the lead's defaults, not reviewed. Core only, no device, no message change; lands before F153 (its preparer was told to add the dependency). The copy-behind-the-horizon finding is filed, see the next line.
- 2026-10-09 lead: the preparer's finding is filed as B212 (no milestone; v4 proposed, v2.1 if the maintainer reads "nothing stuck for good" as covering a device that keeps a picture the others lost).
- 2026-10-09 lead (brief to the executor): V1 to V8 stand as written. Boundaries as the plan draws them; `fork.rs` and `transfer.rs` untouched. Branch cut from main 12d4cd62 (T093 merged), not from `main` by name. The lead ran `roady task ready`/`start`; the executor runs no status command and commits nothing in the store, commits on the task branch with the lead's permission.

## Execution

Assumptions, checked at 12d4cd62 (T093 merged since the plan's 2c8dc2aa):

- `not_on_device` reached only through `SyncEngine::attachments_not_on_device`, that only from `Account::attachments_not_on_device` and tests: held (grep of `not_on_device` over `core/crates`, `core/bindings`). T093 left `not_on_device`, its query and `read_apart` where the plan read them (blobs.rs 663-731).
- `Status.attachments_not_on_device` set only at status.rs:121-123: held.
- A drawing's download goes through the same `downloaded` as a transfer: held (`transfer.rs` `download_answer` calls `downloaded`, which calls `remember_deleted` on 410 and `store_downloaded` on bytes).
- No path between `arrived` and the binding restates after a parked command's answer: held; `restate` is called from application.rs, record.rs, sync.rs, transfer.rs, editor.rs, never from calls.rs.
- `blobs.address` is the primary key (migration 0005): held.
- The fixture deletes the blob on the fake server with no edit, and `device_at` reopens a file: held.

A1 as first written asserted one `StatusChanged` over the whole transfer pass: wrong, a pass raises one per step that moved the status (4 on base). The test now drives the pass step by step (`counted_per_step`) and asserts that each step that moved the count raised its own `StatusChanged`, with the counts [3, 2, 1, 0]; base gives [3, 2, 1].

The new test of the window was first named past 80 characters; rustfmt then puts `{` on the signature line over the limit, so the name was shortened.

Folded in: `attachments.md`'s `attachments_not_on_device` row said every other note is read "from its row"; T092 made it the note index. Rewrapped with this task's sentence, so corrected in the same edit.

Committed on the branch: 9c20b19a (fix and tests, `Closes B172`), 395af85d (docs); tip 395af85d. Gate clean; 1615 passed, 57 ignored.

Not measured: the keystroke cost of the added `deleted_not_held` read (Risks). It reads the `blobs` table by state, as the probes behind `notes_with_pictures_owed` and `notes_with_pictures_too_large` already do on every status; judged not worth a `keystroke_over_a_session` run.

## Review

2026-10-09 reviewer, fresh context, own worktree detached at 395af85d (base 12d4cd62). Exit: accept.

```yaml
gate_at_tip:
  cargo fmt --check: clean
  cargo clippy --all-targets -- -D warnings: clean
  cargo test --no-fail-fast: 1615 passed, 0 failed, 57 ignored
  cairn arch check: no findings
  cairn adr check: no findings
  toolbox awk lines (3): each printed nothing
red_on_base (branch tests checked out onto 12d4cd62):
  a_deleted_picture_is_not_counted_before_the_edit_removing_it_arrives: [3, 2, 1] against [3, 2, 1, 0]
  a_drawing_that_learns_a_picture_deleted_restates_the_count: 0 StatusChanged against 1
  a_drawing_that_stores_a_picture_restates_the_count: 0 against 1
  a_picture_deleted_on_the_account_is_not_counted_after_a_restart: 1 against 0
  the_status_answers_what_a_walk_of_every_note_answers: 6 against 3
  a_picture_not_stored_yet_is_still_counted: green (a guard, as planned)
mutations_at_tip (each reverted):
  index path re-counts the deleted address: pin test 4 against 3; also the window, drawing-deleted and restart tests
  misses path re-counts it (read_apart, notes not open): pin test 4 against 3
  open path re-counts it (read_apart, the open note): pin test 4 against 3
  restate line removed from command_arrived: both drawing tests, 0 against 1
repeat: application_sync "count" (20 tests) and attachments pin filter, 20 runs, all green
boundaries: diff touches only the 8 files the plan names; deleted_not_held, remember_deleted, attachments_of, the owed and too-large reads, the query and its CROSS JOIN comment, read_apart, fork.rs, transfer.rs, note_index.rs, messages, bindings, mobile, migrations unchanged
merge with main 5c730846: git merge-tree shows no conflict (4 files changed on both sides, other passages)
status_cost: not measured. The scale fixture holds at most one blobs row, so its Status row cannot show the read. In a real account the read is a scan of the blobs table by state (no index on state), the same kind the status already makes through owes_uploads (blobs::pending) and the too-large probe. Agree with the executor
```

Nits, no action needed:

- The new drawing test asserts StatusChanged is last, but with no view or note open it is the only event; the order views, open note, status is shown by the code (`calls.rs` extends after `deletion_learnt`), not by a test.
- `attachments.md`'s row says every other note is read "from the note index"; a note the index misses is decoded from its row. The trap it points to says so.
- 2026-10-09 lead: review round 1, exit accept, 0 findings (2 nits: the drawing test pins no event order; the attachments.md row's "from the note index" wording), no signal; the reviewer ran every probe but a timing run (the scale fixture holds one picture row). Rebased onto 5c730846 (B099; four shared files, different passages); core gate re-run by the lead, see below.
- 2026-10-09 lead: rebased tip e5e25a1f; fmt clean, clippy clean, cargo test --no-fail-fast 1620 passed, 0 failed, 57 ignored, adr and arch checks clean (keepclone target, run by the lead).
