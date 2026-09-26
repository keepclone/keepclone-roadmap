# Keep a picture's attach from taking the Undo of a Trash sent while it is out

# Abstract

A pick's pictures are attached one after another while the editor
shows its "bringing pictures in" bar. The screen is not finishing
then, so the more sheet opens and its Delete trashes the note. The
Trash closes the session under the pick: the pictures still waiting
are dropped, and whatever the pick then says — a picture too large,
one in a format the app cannot show — replaces "Note moved to trash"
on the screen beneath and takes its Undo with it. Back during the
same pick waits for every picture (`B132`); the Trash does not.

# Context

Found in `F148`'s review (its `50-result.md`, "Findings to file",
item 4). `B132` governs back during a pick; nothing governs the Trash.

## At 2f34edc0

```yaml
mobile/lib/notes/editor/widgets/editor_bottom_bar.dart:
  157 More: `onPressed: finishing ? null : ...` - enabled while a pick
    is out, since finishing is only _left
mobile/lib/notes/editor/open_note_editor.dart:
  319 bringingPicturesIn => _picks.isNotEmpty; 326 finishing => _left
  335-342 holdLeaveFor: the pick holds leave(), which waits for it
    (_picksAnswered, 402-406)
  1614 trashIt => _leaving (1620-1626): sets _left, _closeSession(),
    then Trash - no wait for _picks or _picturesInFlight
  1799-1800 _takesPictures: false once _sessionClosed, so the pick's
    next attach throws NoteTakesNoPictures
mobile/lib/notes/editor/note_editor_screen.dart:
  814-846 _trash: the question, trashIt, the pop, then
    _sayMovedToTrash over the messenger taken first
mobile/lib/notes/editor/note_pictures.dart:
  137-156 addPictures: the pick's sentence goes through the messenger
    taken before the first await - the screen beneath, after the pop
  188-197 _bringIn: says whatDidNotGoOn(...) after
    removeCurrentSnackBar
mobile/lib/notes/pictures/attach_pictures.dart:
  65-78 _attachOne: NoteTakesNoPictures says nothing, but a picture
    the decoder could not read is counted cannotBeDrawn with no attach
    at all; and the attach in flight when CloseNote is queued answers
    first (the bridge sends one command at a time), so it can still be
    refused too large
```

So after a Trash mid-pick: the pictures already on go to the trash
with the note (Undo brings them back); the ones not yet sent are
dropped without a word; a refusal of the one in flight, or an
undecodable picture anywhere in the pick, is said after the notice
and replaces it. The Trash question's dialog does not stop the pick
either: it runs on while the person reads it.

## Keep

Keep puts a picked picture on the note at once and uploads it in the
background; there is no window in which a trash races the attach, and
the trash's Undo is never replaced by a sentence about the pictures.

## Shapes (open, for preparation)

- **Delete waits for the pick**, as back does: the Trash is sent once
  the pick has answered, so every picture is on the note and in the
  trash with it, and the pick's sentence is said before the notice,
  which then replaces it. Close to `B132`'s rule; a picker that never
  answers holds the Trash (`B132`'s stuck-picker risk).
- **The more sheet (or its Delete) is disabled while a pick is
  out**: the simplest; the person waits for the bar to go.
- **The pick says nothing once the note is trashed**: the notice
  stands, but pictures the person picked are lost without a word.

# Goal

A Trash from the editor while a pick is being attached ends with
"Note moved to trash" and its Undo on the screen beneath, and no
picture of the pick lost without a word.

# Acceptance Criteria

- The shape is chosen with the maintainer and the plan says why.
- A widget test holds a pick's attach (a withholding fake), trashes
  from the more sheet, and sees the notice with Undo still showing
  after the pick has answered, including a pick with one picture the
  core refuses as too large. Red at the base.
- No picture of the pick is dropped without either landing on the
  note or being said.
- `mobile/doc/architecture/editor.md` (the Delete section, beside the
  pick's way out) says what a Trash during a pick does.
- `cd mobile && fvm flutter analyze` is clean and `fvm flutter test`
  is green.

# Evidence

- `F148`'s `50-result.md`, "Findings to file", 4: "a Trash from the
  more sheet while a picture's attach is in flight (not yet
  finishing) closes the session under the attach, and whatever the
  attach then says may replace the notice."
- Read at 2f34edc0: the lines above. Not reproduced in a test or on
  a device.
- `B132` (done): back during a pick; its rule is the one the Trash
  does not follow.
