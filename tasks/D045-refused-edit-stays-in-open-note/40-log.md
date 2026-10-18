# D045 log

- 2026-10-18 lead: prepared under a lead; ready, no signal of its own. The preparer's finding (a refused attach leaves a picture entry a later write stores without bytes) is filed as B240, v2.1.
- 2026-10-18 lead: executor starts in its own worktree from f435e901.

## Execution, 2026-10-18 (branch `doc/D045-a-refused-edit-stays-in-the-open-note`, cut from f435e901, tip a505eca3; after review round 1, e16321bf)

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

## Review, 2026-10-18 (tip a505eca3, base f435e901)

Exit: **back**, three findings. Criteria 1, 3 and 4 shown for what they
name; criterion 2 and the goal ("bound to the code that writes through an
open session") only partly.

Confirmed by reading the code at the tip:

- edit_note (notes.rs 480-485), apply_to_note (1411-1416), attach_picture
  (attachments.rs 200-206), remove_attachment (227-232), purge_label
  (labels.rs 160-172): session first, then the store write.
- merge_edit (sync engine.rs 1530-1572): tombstoned row refused, pending
  import refused, kept copy taken at 1543 and kept at 1570; so after a
  refusal kept_note_is_current (1232-1246) is false and refresh_open_note
  (notes.rs 631-645) imports and writes the session's document.
- note (359-364), listed (338-356) read the session; write_and_follow
  returns no events on Refused (application.rs 282); edit runs
  account_for only on Ok (editor.rs 344-346).
- Dropped by close_note (notes.rs 407-408, engine close writes no
  document), close_every_editor on Start and sign-out (session.rs 644,
  685), reopen_reset_note (616), the refresh on a deleted row (634-637).
- B240 named for the picture case; nothing about the view log.
- Boundaries: `git diff f435e901 a505eca3 --stat` shows five files, none
  under mobile/, no sync.md, no ADR; every changed `.rs` line is `///`;
  no history narration. The two extra sentences (application.rs 262,
  application-api.md 2927 "moved no entry") are in the goal and true.
- `cairn arch check`: no findings. `cairn adr check`: no findings.
  `cairn context` on the five bound paths lists the trap.

Findings:

1. The trap's list "the writes that change the session first"
   (application-api.md 1273-1286) misses three writes that do: move_note
   (notes.rs 867-891, write_rank 1322-1326), keep_copy_content and
   keep_note (copies.rs 91-153, write_either 321-325), and
   strip_purged_after_pull (labels.rs 216-249, a pass step). Their own
   comments already say "as after any failed write to an open note"
   (notes.rs 858-861, copies.rs 80-83, 127-131). copies.rs is not bound:
   `cairn context core/crates/keepclone-core/src/account/copies.rs`
   lists one trap, not this one. The undo entry (1303-1308) also misses
   move_note: its rank on an open note is set_meta through on_session
   (notes.rs 238-241), an undo step. A refused keep_copy_content takes
   pictures off a session with their deletes rolled back, the same as
   the refused remove the trap names.
2. editor.rs 218-221 (close_note) "a change a refused write left on the
   session goes with it" and 253-255 (close_every_editor) "what goes is
   ... a change a refused write left on a session" are false when a
   later write (the next edit, a pass's refresh) has stored it. The two
   other close passages say "that no later write stored" (notes.rs
   414-418, application-api.md 1214-1219).
3. tests/application_account.rs 934, "A refused one moved nothing", is
   the test-side twin of application-api.md 2927, which this change made
   "moved no entry": a refused purge_label has already stripped open
   sessions (labels.rs 149-152). The result's grep did not find it (its
   phrases do not match "A refused one moved nothing"). A comment, not a
   test, so inside the Boundaries.

Not run here: cargo fmt and clippy (the lead runs them in a slot).
- 2026-10-18 lead: review round 1 at a505eca3, exit back, 3 findings (three writes missing from the trap list, two close comments overclaim, one test comment). Executor fixes them for round 2.

## Review round 1, answered (tip e16321bf, base f435e901)

The two commits were folded into one (`git reset --soft f435e901`, then
one commit), so the branch carries a single `Closes D045` footer.

1. Fixed. The trap's list now has `move_note` (notes.rs 867-891 through
   `write_rank` 1322-1326: `on_session` on an open note, then
   `write_records` in the same `checked_write`), `keep_copy_content` and
   `keep_note` (copies.rs 91-153 through `write_either` 321-324: the
   session written, then `write_copy_onto_note` or `write_records`), and
   `strip_purged_after_pull` (labels.rs 216-248: `strip_notes` over
   `open_notes`, then `write_records`). `copies.rs` is bound, and
   `cairn context` on it lists the trap. The undo entry adds
   `move_note`'s rank (`NoteWrite::Meta` with a value is `set_meta`,
   notes.rs 238-241, an undo step; notes.rs 767-769 says every register
   but the trash stamp is one) and names the kept copy's writes (copies.rs
   85-88, "Every write is outside undo") and the strip (labels.rs 214-215,
   "outside undo") as no undo step. The picture paragraph adds a refused
   `KeepCopyContent`: its picture deletes are in the same transaction
   (`write_copy_onto_note` with `dropped`, copies.rs 246-256) and roll
   back, while the sessions keep the entries off. The opening sentence now
   says "or the pass's step fails", since the strip is no command.
2. Fixed. editor.rs `close_note` and `close_every_editor` now say "that no
   later write stored", as notes.rs `close_open_notes` and the
   application-api.md passage do.
3. Fixed. tests/application_account.rs 934 now says "A refused one moved
   no entry", as application-api.md 2940 does. A doc comment, no test
   line changed.

## Review round 2, 2026-10-18 (tip e16321bf, base f435e901)

Exit: **accept**. Each round-1 finding re-checked against the code:

1. Closed. The trap list names move_note (write_rank, notes.rs
   1322-1326), keep_copy_content and keep_note (write_either, copies.rs
   321-325) and strip_purged_after_pull (strip_notes, labels.rs
   465-472). copies.rs is bound: `cairn context` on it lists "A refused
   write leaves the open note ahead of its row". The undo entry names
   move_note's rank (on_session -> set_meta, notes.rs 238-241).
2. Closed. editor.rs close_note and close_every_editor say "that no
   later write stored".
3. Closed. tests/application_account.rs 934 says "moved no entry"; the
   only line changed there is a `///` line.

The two new claims:

- The copy writes and the strip are no undo step: true.
  Session::write_content (document session.rs 531-536), remove_attachment
  (505-510), write_trash_stamp (454-457) and strip_labels (432-435) each
  commit outside undo; strip_notes calls strip_labels on an open session
  (labels.rs 469).
- A refused KeepCopyContent rolls its deletes back: true. The deletes are
  queued by copy_onto_note inside the same transaction as the two note
  writes (sync checked.rs 108-118), which runs in keep_copy_content's
  checked_write. Noticed, not a finding: the copy's own pictures get no
  delete even on success (the note names them), so "the deletes roll
  back" applies to the note's dropped pictures; the effect stated (the
  entries go off with no delete queued) holds for both.

Boundaries hold: `git diff --stat f435e901 e16321bf` shows six files,
none under mobile/, no sync.md, no ADR; every changed `.rs` line is
`///`; no history narration. `cairn arch check` and `cairn adr check`:
no findings. Not run here: cargo fmt and clippy (the lead's slot).
- 2026-10-18 lead: round 2 at e16321bf, exit accept, 0 findings. Rebased without conflict onto 7d7281fb; cargo fmt --check and clippy run by the lead in a slot before the accept.
- 2026-10-18 lead: cargo fmt --check and cargo clippy --all-targets -- -D warnings clean at 6c9854ed (rebased onto 7d7281fb), run in agent3.
- 2026-10-18 lead: rebased without conflict onto f40e0adc: tip 78e67c58; fmt, clippy, cairn adr check and cairn arch check clean in agent3.
