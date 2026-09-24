# Keep a new note holding only a picture when its editor closes

# Abstract

A new note that is given a picture and no words is trashed when its
editor closes, with the snackbar `Empty note discarded`. The shell's
discard asks only whether the title and the body are empty; the old
client counted a picture as content, and so does Keep.

# Context

Found while updating the board on 2026-09-24.

```yaml
mobile, at 1e2fb38:
  lib/notes/editor/open_note_editor.dart leave() (233-250):
    discarding = justCreated && _shown.isEmpty && _shownTitle.isEmpty
    -> _core.trash(noteId); the note's attachments
    (attachments getter, 180-183, _note?.attachments) are not read
  lib/notes/editor/note_editor_screen.dart _leave (188-202): the
    snackbar 'Empty note discarded', then pop
  lib/notes/editor/note_pictures.dart addPictures (125-): the editor's
    add-picture path, open to a note created a moment ago
frontend (the old client):
  lib/notes/domain/note_content.dart holdsContent (26-35): title,
    body text, or hasAttachment - "A photograph is content ... a note
    carrying one attachment and no words is a note the user made on
    purpose" (ADR-0034)
  lib/notes/domain/note_service.dart _discardIfEmpty (797-808):
    reads the note, its document and attachmentCount at close rather
    than taking them from the editor
F006 (archive): "Discard an empty new note on back" - title and body;
  labels, pin and archive are not content. Pictures came later, with
  the attachments work (frontend commits aef4dde, 01d44de)
```

The picture is not lost outright - the note is in the trash for the
retention window - but the person made it on purpose and it vanishes
from the list with a sentence saying it was empty.

`F149` (a label from the view is not content either) does not touch
`leave()`: it already ignores labels - `open_note_editor.dart:244`
asks only `justCreated && _shown.isEmpty && _shownTitle.isEmpty`, and
the `labels` getter at `:178` is read only by the chips - so the two
tasks share no code and do not depend on each other.

## Open question

- Whether the discard reads the note from the core at close, as the
  old client did, or keeps reading the editor's last draw plus
  `attachments`. A picture attached and answered just before back is
  the case that separates them; preparation picks.

# Goal

Closing a new note keeps it when it holds a title, body text or at
least one picture, and discards it only when it holds none of them.

# Acceptance Criteria

- A note created by the editor, given a picture and no words, and
  closed is kept: not trashed, no `Empty note discarded` snackbar, and
  it is in the list.
- A new note with a picture added and then removed, and no words, is
  still discarded with the snackbar.
- Labels, pin and archive are still not content (`F006`'s rule).
- An editor test in `open_note_editor_test.dart` and a screen test in
  `note_editor_screen_test.dart` drive the case through the fake core.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `mobile/lib/notes/editor/open_note_editor.dart:233-250`
- `frontend/lib/notes/domain/note_content.dart:1-35`,
  `frontend/lib/notes/domain/note_service.dart:780-808`
- `F006` - the discard rule
- `ADR-0034` - attachments are a list on the note record
