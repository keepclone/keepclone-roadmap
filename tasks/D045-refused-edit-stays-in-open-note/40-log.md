# D045 log

- 2026-10-18 lead: prepared under a lead; ready, no signal of its own. The preparer's finding (a refused attach leaves a picture entry a later write stores without bytes) is filed as B240, v2.1.
- 2026-10-18 lead: executor starts in its own worktree from f435e901.

## Execution, 2026-10-18 (branch `doc/D045-a-refused-edit-stays-in-the-open-note`, cut from f435e901, tip a505eca3)

Assumptions under "Definition of done", checked at f435e901:

- "A refused write command moved nothing" once in `application-api.md`
  (781), and "every operation was" in that page (1213), `account/notes.rs`
  (414) and `application/editor.rs` (218) only: held.
- No trap in `core/doc` about a refused write leaving the session ahead:
  held (grep for "session ahead", "ahead of its row", "failed write" over
  `core/doc`, `mobile/doc`, `doc`: nothing; `cairn context` on
  `account/notes.rs` listed no such trap).
- `edit_note`, `apply_to_note`, `attach_picture`, `remove_attachment` move
  the session before the store write: held, at the plan's line numbers
  (notes.rs 462-484 and 1402-1421, attachments.rs 177-208 and 216-234).
  B235, B191 and T106 moved none of the lines the plan names.

Risk 1 (the refresh might not store the change) checked by reading, no
probe: `refresh_open_note` passes a note over only when
`kept_note_is_current` holds (engine.rs 1232-1246), which needs the kept
copy to describe the row byte for byte and stand at the session's version.
After a refused write the copy is either gone (`merge_edit` took it,
engine.rs 1543, and returned before `keep`), or keyed to bytes the
rollback took off the row (`keep` at 1570, then the commit failed), or (an
attach refused at `store_sealed`, before the merge) still the row's own
copy at a version the session has moved past. In all three the refresh
imports and writes the session's whole document (notes.rs 639-642). A
deleted row: `read_note` answers `None` for a tombstone (engine.rs 1443),
and the refresh drops the session (notes.rs 631-634); the trap lists that
under what drops the change.

Corrected against the plan: the goal says no sentence or comment in the
core says a refused write moved nothing without saying of what. Two more
said so, beyond the five the plan names, and are fixed the same way:
`application.rs` 262 (`write_and_follow`: "A refusal moved nothing") and
`application-api.md` 2842 ("a refused command moved nothing", in
`LabelsChanged`, now "moved no entry": every label command writes in one
transaction, labels.rs 93, 161, 248, 373). `application.rs` was not in
Files to Modify; it is a comment-only change.

Left alone: `tests/application.rs` 1189, "A refusal moved nothing, so
the open view is told nothing". It is about a `Trash` of a note this
device does not hold, refused before anything moves, so it is true; and
it is in a test, which the Boundaries keep out.

Left out of the trap, per Boundaries: the view log after a refused edit
(`account_for` runs only on success, editor.rs 340-342).

No ADR-0043 change was needed: its "a refusal writes nothing" (r3) is
about `ViewOutOfDate`, refused before the session moves.

The plan's `cargo fmt --check` and `cargo clippy` were not run here: the
lead's brief says this worktree has no cargo target and the core builds
only in the slots. The change is doc comments only (no `.rs` line outside
`///` changed); the lead runs both in a slot before the accept.
