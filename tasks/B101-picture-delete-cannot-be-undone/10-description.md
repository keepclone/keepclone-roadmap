# Take a picture's delete out of undo, and say so when it is confirmed

# Abstract

Deleting a picture from a note can be undone today, and the undo is
broken. `RemoveAttachment` is an undoable document edit, but the same
call also queues the picture's bytes for deletion. Undo then puts the
picture's entry back on the note while its bytes are going from the
account. The maintainer, 2026-09-23: a picture delete has no undo, as
in Keep, and the viewer's confirm dialog tells the person it cannot be
undone. ADR-0014 §5 already says so ("it asks first ... with no
undo"); this task makes the code agree with it.

# Context

## What the code does now

- Core: `Account::remove_attachment`
  (`core/crates/keepclone-core/src/account/attachments.rs`) runs
  `Session::remove_attachment`, an ordinary commit and so an undo
  step, then `engine.write_note_removing_blob`
  (`core/crates/keepclone-sync/src/engine.rs`). That writes the note
  and, when no other note names the address, queues the blob's delete
  (`blobs::queue_delete`, a `blob_deletes` row). The next pass sends
  the delete to the account.
- Undo restores the entry on the document and nothing else: the
  `blob_deletes` row stays, the delete is still sent, and the note
  names an address the account has deleted. This device keeps its own
  bytes (the free keeps every named row), so it draws the picture
  while every other device answers `BlobDeleted`.
- The removal reaches only an open note (`NoteNotOpen` otherwise);
  there is no delete from the list. A trashed note refuses it with
  `NoteInTrash` (B087, `Command::Edit` is in `writes_into_the_note`).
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

## Decided in preparation (open to veto; the maintainer was away)

1. **Outside undo, the shape of `B080`'s strip and `B105`'s trash
   stamp**, not a cleared history: the removal is committed in one
   commit outside undo, so the person's earlier steps stay and the next
   Undo takes the edit before the delete. Clearing the note's history
   was rejected: it throws away the typing the person may still want
   to take back, for nothing the outside-undo commit leaves open.
2. **The dialog's words**: the title stays "Delete this image?", as
   Keep asks it; the body is "This cannot be undone.", the sentence
   the delete-forever and empty-trash dialogs already end on.

# Goal

A picture delete is final: it leaves no undo or redo step that could
bring the entry back without its bytes, and the viewer's confirm dialog
says so before the person confirms.

# Acceptance Criteria

- Core: after `RemoveAttachment` on an open note, no sequence of Undo
  and Redo brings the picture's entry back — including undoing and
  redoing the attach step that put it there. Tests in
  `keepclone-core/tests/application_editor.rs` pin it and were seen
  red against today's code.
- Core: an edit the person made before the delete is still taken back
  by the next Undo, and put back by Redo, with the picture still gone.
- Core: a delete of a picture pulled from another device into an open
  note is likewise never brought back by an Undo or Redo here.
- Core: the removed picture's delete is still queued as today, and a
  picture on a trashed note is still refused `NoteInTrash`.
- Core: `core/doc/architecture/` says a picture's removal is not an
  undo step, and why: the bytes go with it (`document.md` beside the
  strip and the trash stamp, `application-api.md`, `attachments.md`).
- Shell: the viewer's confirm dialog says "This cannot be undone."; a
  widget test finds the sentence and was seen red.
- `mobile/doc/architecture/pictures.md` says the same.
- No `Command`, `Operation`, `Reply`, `Failure` or `Note` field
  changes; the bindings are not regenerated.
- The core and mobile gates in `CLAUDE.md` are clean.

# Evidence

- `F116`'s `50-result.md`, Follow-up, "Undo after deleting a picture"
- `core/crates/keepclone-core/src/account/attachments.rs`,
  `remove_attachment`
- `core/crates/keepclone-sync/src/engine.rs`,
  `write_note_removing_blob`; `blobs.rs`, `free_unnamed`
- `mobile/lib/notes/pictures/attachment_viewer.dart`,
  `_confirmDeletion`
- `B080`'s and `B105`'s `50-result.md` (the outside-undo shape)
- ADR-0014 §5 ("with no undo")
- The maintainer's decision of 2026-09-23
