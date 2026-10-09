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
