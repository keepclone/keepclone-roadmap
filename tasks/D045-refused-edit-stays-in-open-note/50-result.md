# D045 result

Branch `doc/D045-a-refused-edit-stays-in-the-open-note`, cut from
`f435e901`, tip `e16321bf` (one commit). Run under a lead: the lead's
brief took over the status changes (`roady task start` / `roady task
review` were not run here) and the commit (committed on the task branch
with the lead's permission; not pushed).

## Commit

```
doc(core): say that a write the store refused stays in the open note

Every write to an open note changes its session before it stores the
row, and nothing puts the session back when the store refuses. A read
then shows the change, the next write stores it, and a close drops it.
No core page said so, and nine passages said a refused write moved
nothing or that every operation was stored. A trap under the editor
session now names each write that does this, names the picture case
as B240's defect, and the passages say what was and was not stored.

Closes D045
```

## Summary

A new trap, "A refused write leaves the open note ahead of its row", under
"The editor session" in `core/doc/architecture/application-api.md`, right
after "What `Start` does to a session". It binds the five core files that
write through an open session and the mobile editor. It says which writes
move the session first, what a read answers after a refusal, what stores
the change later, what drops it, the undo step, and the picture case as
`B240`'s defect. Nine passages that said a refused write moved nothing, or
that every operation was stored, now say of what: the plan's five (its
`editor.rs` item covers two comments) and three more that said the same.
Comments and docs only.

## Acceptance Criteria

### 1. The heading, the block, the bindings; `cairn context` lists it

Evidence: `cairn context` on the six bound paths at the tip lists "A
refused write leaves the open note ahead of its row" for all six (no
`for` line, which is how cairn prints a trap that binds every path asked)
and sends the reader to
`core/doc/architecture/application-api.md#a-refused-write-leaves-the-open-note-ahead-of-its-row`.
On the base `cairn context` on `account/notes.rs`,
`account/attachments.rs`, `account/labels.rs` and
`mobile/lib/notes/editor/open_note_editor.dart` listed twelve, two, four
and 27 traps, none of them this one; the review found `copies.rs` listed
one trap, not this one, before it was bound.

The block, as committed (application-api.md 1253-1262):

```yaml
trap:
  binds:
    - core/crates/keepclone-core/src/account/notes.rs
    - core/crates/keepclone-core/src/account/attachments.rs
    - core/crates/keepclone-core/src/account/labels.rs
    - core/crates/keepclone-core/src/account/copies.rs
    - core/crates/keepclone-core/src/application/editor.rs
    - mobile/lib/notes/editor/open_note_editor.dart
```

### 2. The prose says each of the five things

Each claim, and the code that makes it true. Line numbers are at the base
`f435e901`; no `.rs` line outside a comment changed, so the code is the
same at the tip, a few lines lower in the files whose comments grew.

| Claim in the trap | Code |
|---|---|
| `Edit`, `Undo`, `Redo` change the session, then `write_note` | `account/notes.rs` `edit_note`: `run_on_session` (477) then `self.engine.write_note(note_id, session.document())?` (482) |
| A register of an open note (pin, archive, colour, label, trash stamp): `on_session`, then `write_note` | `account/notes.rs` `apply_to_note`: `write.on_session(session)?` then `write_note` (1408-1412); `set_note_meta` and `set_note_label` call it (776, 818) |
| Attach and remove change the session, then write with the blob | `account/attachments.rs` `attach_picture`: `session.add_attachment` (200) then `write_note_with_blob` (201-206); `remove_attachment`: `session.remove_attachment` (227) then `write_note_removing_blob` (228-232) |
| `move_note` ranks an open note through its session inside the move's transaction | `account/notes.rs` `move_note` (867-891) -> `write_rank`: `write.on_session(session)?` then `checked.write_records` (1322-1326) |
| `keep_copy_content`, `keep_note` write the note and the copy through open sessions inside the transaction | `account/copies.rs` `keep_copy_content` (91-114) -> `Keeping::write` (232-258), `keep_note` (134-153) -> `trash_the_copy` (157-168); both through `write_either`, which writes the open session (321-324) |
| `purge_label` strips open sessions inside the transaction | `account/labels.rs` 149-152 and `purging.write(checked, open_notes)` inside `checked_write` (161-172) |
| `strip_purged_after_pull`, in a pass step, strips open sessions then writes | `account/labels.rs` 216-248: `strip_notes(&mut self.open_notes, ...)` (232-241), then `self.engine.write_records(&edits)` (248) |
| The transaction rolls back, nothing puts the session back | `keepclone-sync` `engine.rs` `write_all` runs in `storage.transaction` (862-863), and `checked_write` in one transaction; no caller restores the session on `Err` |
| A read answers the session | `account/notes.rs` `note` (359-364), `listed` (338-356) |
| The refused command reprojects nothing, raises nothing | `application.rs` `write_and_follow`: `Reply::Refused { .. } => return (reply, Vec::new())` (279) |
| The next write stores it: an edit, or a pass's refresh | `edit_note` and `apply_to_note` write the session's whole document; `refresh_open_note` imports and writes `session.document()` (notes.rs 639-642), from `refresh_open_notes`, run by `bring_open_notes_up` in every record step (`account.rs` 400, 446) |
| The refresh does not pass the note over | `nothing_reached` -> `kept_note_is_current` (engine.rs 1232-1246) needs a kept copy keyed to the row's bytes at the session's version; after a refusal the copy is taken (`merge_edit` 1543), or keyed to rolled-back bytes (1570), or at an older version (40-log) |
| A fault that stays refuses those too | the same `merge_edit` path in the same store |
| Dropped by CloseNote, Start, sign-out, fork reset, a deletion, the process ending | `close_note` removes the session and writes no document (notes.rs 406-409); `close_every_editor` -> `close_open_notes` on `Start` and sign-out (editor.rs 260-266); `reopen_reset_note` removes it (notes.rs 613); a tombstoned row reads `None` (engine.rs 1443) and the refresh removes the session (notes.rs 631-634); sessions are in memory (`open_notes`) |
| The undo step | an `Edit`'s commit, an `apply_to_note` register and `move_note`'s rank (`NoteWrite::Meta` with a value is `session.set_meta`, notes.rs 238-241; every register but the trash stamp is an undo step, 767-769) go on the stack before the write; the trash stamp is outside undo (1397-1401); attach and remove are no undo step (attachments.rs 156-161, 212-215); the kept copy's writes are outside undo (copies.rs 85-88); the strip is outside undo (labels.rs 214-215); `Undo`/`Redo` run on the session before the write (notes.rs 516-517) |
| The picture case, `B240` | `write_note_with_blob` comment (engine.rs 976-978); a later `write_note` carries no blob and no delete (engine.rs 815-821); a refused `KeepCopyContent` rolls back the deletes `write_copy_onto_note` queues for `dropped` (copies.rs 246-256) while the sessions keep the entries off |

### 3. The five sentences are true as written

Lines in "Where" are at the tip.

| Where | Before | After |
|---|---|---|
| `application-api.md` 781-785 | "A refused write command moved nothing, so it reprojects nothing and raises nothing; a refused pass may have pulled, ..." | "A refused write command stored nothing, so it reprojects nothing and raises nothing, though an open note's session may already hold its change ("A refused write leaves the open note ahead of its row" below); a refused pass may have pulled, ..." |
| `application-api.md` 1214-1219 | "**Closing seals**, so nothing a person wrote is lost — every operation was already stored — and what goes is the undo stack and the held carets." | "**Closing seals**, so every operation the store took is kept — each was stored as it was made — and what goes is the undo stack, the held carets, and a change the store refused that no later write has stored (... below)." |
| `account/notes.rs` 414-418, `close_open_notes` | "Nothing written is lost — every operation was stored as it was made — and what goes is the undo stack and the anchors." | "Every operation the store took is kept — each was stored as it was made — and what goes is the undo stack, the anchors, and a change a refused write left on a session that no later write stored (`application-api.md`, ...)." |
| `application/editor.rs` 217-223, `close_note` | "The note itself is untouched: every operation was written as it was made." | "The note itself is untouched: every operation the store took was written as it was made, and a change a refused write left on the session that no later write stored goes with it (`application-api.md`, ...)." |
| `application/editor.rs` 254-258, `close_every_editor` | "Closing seals, so nothing written is lost; what goes is the undo stack and the held carets." | "Closing seals, so nothing the store took is lost; what goes is the undo stack, the held carets, and a change a refused write left on a session that no later write stored ([`Application::close_note`])." |
| `account.rs` 483-487, `close` | "An open note's edits are already stored." | "Every edit of an open note the store took is already stored; a change a refused write left on its session is not, and goes with the account (`application-api.md`, ...)." |

Three more, beyond the plan's five (40-log says why):

| Where | Before | After |
|---|---|---|
| `application.rs` 262-266, `write_and_follow` | "A refusal moved nothing, so nothing is reprojected and no event is raised" | "A refusal stored nothing, so nothing is reprojected and no event is raised, though an open note's session may hold its change (`application-api.md`, ...)" |
| `application-api.md` 2940, `LabelsChanged` | "and a refused command moved nothing." | "and a refused command moved no entry." — each label command writes the labels record in one transaction (labels.rs 93, 161, 248, 373) |
| `tests/application_account.rs` 934, doc comment of `a_refused_command_and_a_note_command_do_not_read_the_labels` | "A refused one moved nothing" | "A refused one moved no entry" — a refused `purge_label` has already stripped open sessions (labels.rs 149-152) |

What made them true is the code in criterion 2 (session moved first,
store write after, transaction rolled back, close writes no document).

Check that fails without the change: `git grep -n` for "A refused write
command moved nothing", "every operation was", "Nothing written is
lost", "nothing written is lost", "edits are already stored", "A refusal
moved nothing", "a refused command moved nothing" and "A refused one
moved nothing" over `core/` finds ten lines at `f435e901` and one at the
tip. The one left is `core/crates/keepclone-core/tests/application.rs`
1189, "A refusal moved nothing, so the open view is told nothing", in
`a_command_naming_a_note_this_device_does_not_hold_is_refused`: a `Trash`
of a note this device does not hold is refused before anything moves, so
it is true as written.

### 4. `cairn arch check` reports no finding for the new block

`cairn arch check` at the tip: `no findings`. It would report a finding
for a bound glob that matches no tracked path, or a block with no heading
above it; the base has no such block, so on the base the same command
says nothing about this one — criterion 1's `cairn context` is the check
that fails there.

## Changes

```yaml
core/doc/architecture/application-api.md:
  the new trap under "The editor session"; 781-785, 1214-1219 and 2940
  say what a refusal did and did not store
core/crates/keepclone-core/src/account/notes.rs:   close_open_notes' doc comment
core/crates/keepclone-core/src/application/editor.rs: close_note's and close_every_editor's doc comments
core/crates/keepclone-core/src/account.rs:          close's doc comment
core/crates/keepclone-core/src/application.rs:      write_and_follow's doc comment
core/crates/keepclone-core/tests/application_account.rs: one test's doc comment
```

## Tests

- `cairn arch check`: no findings. `cairn adr check`: no findings.
- `cairn context` on the six bound paths: lists the trap (criterion 1).
- Changed Rust lines that are not `///`: none (`git diff -U0 f435e901 --
  "*.rs"`, filtered to `+`/`-` lines without `///`, is empty). No added
  line is over 80 characters.
- Not run here: `cd core && cargo fmt --check` and `cd core && cargo
  clippy --all-targets -- -D warnings` (the plan's Definition of done).
  This worktree has no cargo target and the core builds only in the
  lead's slots; the lead runs both there before the accept. The only Rust
  change is doc-comment text; the one intra-doc link added,
  `[`Application::close_note`]` in `application/editor.rs`, is the same
  link that file already uses at 228.
- No test added (veto row 4); no probe written: reading settled every
  claim (40-log).

## Documentation

- Updated: `core/doc/architecture/application-api.md` (above).
- Left alone, per Boundaries: `core/doc/architecture/sync.md` (its B050
  trap is true), `account/labels.rs`'s `purge_label` comment (true),
  `mobile/doc/architecture/editor.md` (B200 edits it; veto row 6), every
  ADR (ADR-0043 r3 is about `ViewOutOfDate`, refused before the session
  moves).

## Follow-up

- `B240` (filed): the picture case. Its fix rewrites the trap's picture
  paragraph, and, if it rolls back every refused write, the whole trap.
- `mobile/doc/architecture/editor.md`, the lock's third cause: "what the
  session held is lost at the close unless it was copied out" leaves out
  that a pass's refresh may store it first. Left for after `B200` (veto
  row 6).

Tip after the rebases onto 7d7281fb and f40e0adc: 78e67c58 (the same change; cargo fmt --check, clippy and the cairn checks rerun green by the lead in agent3).
