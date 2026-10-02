# Result: F135

## Commit

`215b376` on `review/F135`, one commit on `76ed6dd`: the executor's
`d1d48d2` plus the reviewer's presence check in T3 (40-log.md, Review).

```text
feat(sync): say on the sync screen which notes hold a too-large picture

ADR-0032 names the sync screen as one of the three places a picture
the server refused as too large is said, and mobile/'s said nothing
of it: the set-aside section drew held and quarantined rows only.

Each note in Status.notesWithPicturesTooLarge now gets a card after
those rows, titled "Note · <id head>" as a held row is and saying the
count in the old client's sentence. The refusal is for good, so the
card offers no retry; "Open note" pushes the editor, where the tile
wears the mark and the viewer deletes. That is a new sync -> editor
edge. The cards come from the status on every build, so deleting the
picture takes the card away; "nothing is set aside" now needs all
three lists empty.

Closes F135
```

## Summary

The sync screen's "What is set aside" section lists one card per note
holding a picture the server refused as too large, after the held and
quarantined rows. The entries are the core's (`F139`'s `{noteId,
pictureCount}`, trashed notes left out); nothing in Dart counts a
`Delivery`. Health, badge, summary and banners do not move.

Where to look: `SetAsideSection.build` (one lazy list: an optional
sentence, then rows, then cards) and `PicturesTooLargeCard._open` (the
route into the editor, handed the screen's presence as the list hands
it).

## Changes

```yaml
mobile/lib/sync/sync_words.dart:
  picturesTooLargeFor(count), the old client's sentence verbatim
mobile/lib/sync/widgets/set_aside_card.dart:
  SetAsideSection takes the presence and the entries; the sentence
  "nothing is set aside" needs rows and entries empty; a refused rows
  read still draws the entries; PicturesTooLargeCard with "Open note"
mobile/lib/sync/sync_screen.dart:
  hands status.notesWithPicturesTooLarge down on every build
mobile/test/sync/sync_screen_test.dart:
  six tests in "the notes holding a picture too large for the server";
  the world's status is mutable and its presence reachable, and it
  answers OpenNote and Note for the pushed editor
mobile/doc/slices/sync/meta.yml:
  edge editor via mobile/lib/notes/editor/note_editor_screen.dart
mobile/doc/slices/sync/sync.md:
  two edges; editor and pictures reach sync_presence.dart back
mobile/doc/architecture/sync.md:
  Status's answer, the surface tree, the set-aside rule, and a section
  on why the card opens the note and never retries
```

## Tests

- `fvm dart format .` 0 changed; `fvm flutter analyze` no issues;
  `fvm flutter test` 1313 passed (1307 at the cut, plus six).
- `cairn arch check`: 10 findings, all core-registry "unused" notices,
  as at the cut; the new import is declared.
- `grep -rln note_editor_screen.dart mobile/lib/sync`:
  `set_aside_card.dart` only.
- T1-T4 each seen red against its mutation (40-log.md has the table).

Not run on a device. Phone check:

1. With a picture larger than the server's per-picture limit attached
   to a note, after a sync: the sync screen shows "Note · <8 chars>"
   and "1 picture is too large for this server. Delete it from its
   note." under "What is set aside", with "Open note" and no Retry.
2. "Open note" opens that note; its tile wears "Too large to upload".
3. Delete the picture in the viewer, go back: the card is gone, and
   with nothing else set aside the section says "No record is held, …".
4. Trash that note instead: the card goes; restore it: it comes back.
5. Two refused pictures in one note read "2 pictures are too large …
   Delete them from their note."

Dropped by the maintainer on 2026-10-03: never run on a device; not
tracked further.

## Documentation

Updated the sync architecture page and the sync slice page with the
registry. `ADR-0032` unchanged: this implements it. `frontend/` read,
not touched.

## Follow-up

- `sync` and `editor` now reach each other (`editor -> sync` since
  F116 via `sync_presence.dart`, `sync -> editor` here via
  `note_editor_screen.dart`). `cairn arch check` does not refuse it.
  If the maintainer wants the edge one way, the side that should move
  is `editor`'s: the presence it is handed could arrive as a narrower
  port owned outside `sync` (or the pictures' "waiting for space" read
  off a value the list hands), leaving `sync -> editor` as a route.
- The notes list is not paused under the sync screen, so an editor
  opened from it reprojects the list's view per keystroke (the plan's
  Risk; correct, slower).

## Device check, 2026-09-24, build 044e912

Not testable as walked. An 11.17 MB gallery picture uploaded without a refusal, because the picker (image_picker's maxWidth, maxHeight and imageQuality in DevicePicturePicker) shrinks the picture before it reaches the core's 10 MiB cap. The check needs a server with a lower limit: set keepclone.attachment.max-blob-size (backend AttachmentProperties.maxBlobSize) below the size of a picked picture. The same note is on T048.
