# Keep a Restore sent from the open editor out of its undo

# Abstract

A Restore sent while the note is open in the editor (`F140`'s snackbar
Restore) becomes an undo step. The next Undo puts the note back in the
trash with its first stamp, and Redo is then refused with
`NoteInTrash`. Restoring a note is not an edit the person expects
Undo to take back.

# Context

## What the code does now

`Command::Restore` runs `write_meta(note_id, TrashedAt, None)`
(`core/crates/keepclone-core/src/application.rs`). This ends in
`Account::set_note_meta` and `apply_to_note`
(`core/crates/keepclone-core/src/account/notes.rs`). When a session
holds the note open, `apply_to_note` writes through the session, and
the session records the write as an undo step. The doc comment above
`apply_to_note` states this cost for every register (pinned,
archived, colour, trash stamp).

`B087`'s review confirmed it with a probe (not kept): open a trashed
note, send Restore, and `can_undo` is true. Undo answers `Edited` and
the note is back in the trash with its first stamp. Redo then answers
`NoteInTrash`. `application-api.md` now describes this behaviour; it
does not say it is right.

## The suggested fix

Write `TrashedAt` outside undo, the way the label strip does.
`Session::strip_labels`
(`core/crates/keepclone-document/src/session.rs`) commits what is
pending, writes, and then calls `commit_outside_undo()`. Undo then
skips the write, and the person's own last edit is still the next
step. `B080` measured on Loro 1.16 that a commit outside undo splits
an open typing group into two steps and brings nothing back.

## Decided in preparation (open to veto)

1. **The trash stamp goes outside undo whichever way it moves**, Trash
   as well as Restore. The mobile shell closes the session before it
   sends Trash (`OpenNoteEditor._leaving`), so today Trash reaches an
   open session only from another shell or a test. Kept as an undo
   step, it would be one no press can reach while the note is trashed
   (`B087` refuses Undo there) and the first one reached after a
   Restore, which puts the note back into the trash or spends a press
   on nothing. The rule is keyed on the register, not on the command.
2. Pinned, archived, colour and rank stay undo steps, as the doc
   comment on `apply_to_note` says. This task does not change that.
3. After a Restore sent here, the next Undo takes the edit made before
   the note was trashed. A commit outside undo leaves the steps already
   on both stacks in place (`Document::commit_outside_undo`), which is
   how the pulled restore in `B087`'s test already behaves.

Keep is the reference: its editor's undo takes back what was typed;
trashing and restoring a note are never steps of it. The maintainer's
walk of build `044e912` (F140, step 7: open a note from Trash, tap the
snackbar's Restore) is the most common way in: the Undo button lights
on a note nobody edited, and pressing it trashes the note.

`F141`'s review finding (a second `Trash` restarting the window) is not
part of this task: `B087` fixed it in `Application::trash`, which now
answers `Done` and writes nothing for a note already in the trash.

# Goal

A Restore sent while the note is open leaves no undo step. The next
Undo takes the person's last edit, and nothing puts the note back in
the trash.

# Acceptance Criteria

- After a Restore sent with the note open, and no edit made before,
  the note reads `can_undo` false, and neither Undo nor Redo trashes
  it again. A test in `keepclone-core/tests/application_editor.rs`
  pins it and fails on today's code.
- An edit made before the note was trashed is the next Undo after the
  Restore, and Redo puts it back, the note live throughout. Pinned
  for a Trash sent with the note open and for a trash pulled from
  another device, each failing on today's code.
- A Trash or Restore on a note no session holds behaves as before.
- Pinned, archived and colour written to an open note are still undo
  steps.
- `core/doc/architecture/application-api.md`: the undo sentence says
  that a Restore sent here is no undo step, and why. The doc comment
  above `apply_to_note` says the same, and
  `core/doc/architecture/document.md` names the trash stamp beside the
  untick and the strip as a session write outside undo.
- The core gate in `CLAUDE.md` is clean.

# Evidence

- `B087`'s `40-log.md` (review, "Re-derived") and `50-result.md`
  (Follow-up): the probe and the suggested fix
- `core/crates/keepclone-core/src/application.rs`,
  `Command::Restore`
- `core/crates/keepclone-core/src/account/notes.rs`,
  `set_note_meta` and `apply_to_note`
- `core/crates/keepclone-document/src/session.rs`, `strip_labels`
  (the outside-undo shape)
- `core/doc/architecture/application-api.md`, the undo sentence
- `F140` (archive): the snackbar Restore that sends it
- `core/crates/keepclone-core/tests/application_editor.rs`,
  `a_trashed_note_with_milk` and `milk_trashed_there`: the two
  fixtures the new tests start from
- `mobile/lib/notes/editor/open_note_editor.dart`, `trashIt` and
  `_leaving`: the session closes before Trash is sent
