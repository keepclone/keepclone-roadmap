# Keep a new note holding only a picture when its editor closes

# Abstract

A new note that is given a picture and no words is trashed when its
editor closes, with the snackbar `Empty note discarded`. The shell's
discard asks only whether the title and the body are empty; the old
client counted a picture as content, ADR-0034 says a picture keeps the
note, and so does Keep.

# Context

Found while updating the board on 2026-09-24.

```yaml
mobile, at 0cddf6b:
  lib/notes/editor/open_note_editor.dart leave() (239-251):
    discarding = justCreated && _shown.isEmpty && _shownTitle.isEmpty
    -> _core.trash(noteId); the note's attachments
    (attachments getter, 180-183, _note?.attachments) are not read
  lib/notes/editor/note_editor_screen.dart _leave (188-202): the
    snackbar 'Empty note discarded', then pop
  lib/notes/editor/note_pictures.dart addPictures (125-166): the
    editor's add-picture path, open to a note created a moment ago
frontend (the old client):
  lib/notes/domain/note_content.dart holdsContent (16-35): title,
    body text, or hasAttachment - "A photograph is content ... a note
    carrying one attachment and no words is a note the user made on
    purpose" (ADR-0034)
  lib/notes/domain/note_service.dart _discardIfEmpty (792-808):
    reads the note, its document and attachmentCount at close rather
    than taking them from the editor
doc/adr/0034 (175-180): "a note carrying one attachment and nothing
  else is not empty ... closing the editor that created it does not
  discard it" - the shell contradicts it; this task restores it
F006 (archive): "Discard an empty new note on back" - title and body;
  labels, pin and archive are not content.
```

The picture is not lost outright - the note is in the trash for the
retention window - but the person made it on purpose and it vanishes
from the list with a sentence saying it was empty.

**Back while an attach is in flight is the case the fix is judged on.**
The editor draws a picture only after the attach answers and a refresh
reads the note, and that refresh does nothing once the session is
closing; and a read sent beside `CloseNote` is not ordered after the
attach, because each dispatch runs on frb's worker pool (F149's trap).
So the decision is made from a read of the note sent after the picture
operation in flight has answered, as the old client read at close -
not from the editor's last draw.

`F149` does not touch `leave()`. `B121` (whitespace is not content) is
the text half of the same rule; this task names that half and leaves
its reading as it is, so `B121` edits one getter.

# Goal

Closing a new note keeps it when it holds a title, body text or at
least one picture, and discards it only when it holds none of them -
including when the person backs out while a picture is still going on.

# Acceptance Criteria

- A note created by the editor, given a picture and no words, and
  closed is kept: not trashed, no `Empty note discarded` snackbar, and
  it is in the list.
- A picture not yet delivered (`owed`) or refused by the account
  (`tooLarge`) keeps the note like a delivered one.
- Backing out while the attach's answer is still held keeps the note
  once the answer lands.
- A new note with a picture added and then removed, and no words, is
  still discarded with the snackbar; a new note with nothing is too.
- Labels, pin and archive are still not content (`F006`'s rule).
- Leaving a note with words, or a note the editor did not create,
  sends no additional command.
- Editor tests in `open_note_editor_test.dart` and screen tests in
  `note_pictures_test.dart` drive the cases through the fake core.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `mobile/lib/notes/editor/open_note_editor.dart:239-251, 1265-1283,
  1356-1383` (at 0cddf6b)
- `mobile/lib/core/bridge_core_client.dart:66-71`,
  `mobile/doc/architecture/notes-list.md:699-703` - dispatch order
- `frontend/lib/notes/domain/note_content.dart:1-35`,
  `frontend/lib/notes/domain/note_service.dart:780-808`
- `doc/adr/0034-attachments-are-a-list-on-the-note-record.md:175-180`,
  `doc/architecture/records.md:124-127`
- `F006` - the discard rule
