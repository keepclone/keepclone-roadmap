# Take a picture's delete out of undo, and say so when it is confirmed

# Abstract

Deleting a picture from a note can be undone today, and the undo is
broken. `RemoveAttachment` is an undoable document edit, but the same
call also queues the picture's bytes for deletion. Undo then puts the
picture's entry back on the note while its bytes may already be gone.
The maintainer, 2026-09-23: a picture delete has no undo, as in Keep,
and the viewer's confirm dialog tells the person it cannot be undone.

# Context

## What the code does now

- Core: `Account::remove_attachment`
  (`core/crates/keepclone-core/src/account/attachments.rs`) runs
  `session.remove_attachment(address)`, an ordinary commit and so an
  undo step, then `engine.write_note_removing_blob`
  (`core/crates/keepclone-sync/src/engine.rs`). That writes the note
  and, when no other note names the address, calls
  `blobs::queue_delete`. The next transfer pass deletes the bytes.
- Undo (`application/editor.rs`, `undo` / `rewind`) then restores the
  entry. The note names an address whose bytes are gone or going, on
  this device and on the account.
- Shell: the viewer asks "Delete this image?" with Cancel and Delete
  (`mobile/lib/notes/pictures/attachment_viewer.dart`,
  `_confirmDeletion`); `mobile/lib/notes/editor/note_pictures.dart`,
  `_remove`, sends `RemoveAttachment` through the editor. The editor's
  Undo after that puts the tile back.

Found in `F116`'s result ("Undo after deleting a picture", Follow-up)
and its review.

## Keep

Keep asks "Delete this image?" in the viewer and offers no undo after
it. The maintainer's decision follows Keep, and adds that the dialog
says the delete cannot be undone.

## The core half: how the removal leaves the undo history

The preparer chooses, and the plan says which:

- **A. Outside undo, as `B080`'s purge removal.** `B080` took a
  label purge off open notes with one `commit_outside_undo`
  (`Session::strip_labels`), so undo skips it and the person's own last
  edit stays the next press. The same shape here: commit what is
  pending, remove the entry, commit outside undo. B080 measured on Loro
  1.16 that a commit outside undo splits an open typing group into two
  undo steps and brings nothing back.
- **B. Clear the note's undo history at the delete.** Simpler to
  reason about: nothing before the delete can be undone either. It
  loses the person's earlier undo steps in that note.

A is the default unless preparation finds a reason against it. Under
A, check that no earlier step on the stack can bring the entry back,
for example undoing a step that is the attach itself and then redoing
it.

## Open questions (for preparation)

1. A or B above.
2. The dialog's exact words. "Delete this image?" stays the title, as
   Keep asks it; the body line is new (for example "This can't be
   undone.").

# Goal

A picture delete is final: it leaves no undo step that could bring
the entry back without its bytes, and the viewer's confirm dialog says
so before the person confirms.

# Acceptance Criteria

- Core: after `RemoveAttachment`, `Undo` does not bring the picture's
  entry back; a test in `keepclone-document` (session) or
  `keepclone-core/tests/application_editor.rs` pins it and is seen red
  against today's code.
- Core: an edit the person made before the delete is still undone by
  the next Undo (under A), or the history is empty (under B); a test
  pins whichever was chosen.
- Core: `core/doc/architecture/` (the attachments page, and the
  document page where undo is described) says a picture's removal is
  not an undo step, and why: the bytes go with it.
- Shell: the viewer's confirm dialog says the delete cannot be undone;
  a widget test finds the sentence.
- Shell: after a confirmed delete, the editor's Undo does not bring the
  tile back; a widget test over the fake core, or the core test above
  if the shell has nothing of its own to pin.
- `mobile/doc/architecture/pictures.md` says the same.
- The core and mobile gates in `CLAUDE.md` are clean.

# Evidence

- `F116`'s `50-result.md`, Follow-up, "Undo after deleting a picture"
- `core/crates/keepclone-core/src/account/attachments.rs`,
  `remove_attachment`
- `core/crates/keepclone-sync/src/engine.rs`,
  `write_note_removing_blob`
- `mobile/lib/notes/pictures/attachment_viewer.dart`,
  `_confirmDeletion`
- `B080`'s `50-result.md` (the outside-undo shape)
- The maintainer's decision of 2026-09-23
