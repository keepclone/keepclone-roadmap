# Keep the trash's Undo when a note is deleted while its pictures attach

# Abstract

While pictures picked for a note are still being attached, the editor's
Delete is still available. Deleting then drops the pictures not yet
attached without a word, and any message the attach gives afterwards (a
picture too large, one the app cannot show) replaces "Note moved to
trash" and takes its Undo away. Going back during the same attach waits
for it (B132); Delete does not.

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
the trash's Undo is never replaced by a sentence about the pictures. (As
reported in filing; nothing in this repository records Keep's attach.)

## Decided (default, open to veto in `30-plan.md`, 2026-10-07)

**The Trash waits for the pick, as back does.** `_leaving` (the trash
and delete forever) waits for a held pick before it closes the
session, the way `leave()` does since `B132`: every picture that can
go on goes on and is trashed with the note, the pick's own sentence is
said first, and "Note moved to trash" with Undo then replaces it. A
picker that never answers holds the Trash as it holds back; back still
pops. `editor.md` ("Back waits for the pick the person made") already
names a Delete that closes the session under a pick as what a held way
out must not do. Rejected: greying More while a pick is out (takes
Labels and Delete away, and a stuck picker greys it for good), and the
pick saying nothing once trashed (pictures lost without a word).

Re-read at 688e613c: `_leaving` is `open_note_editor.dart:1908-1914`,
unchanged in substance. Mobile only: the fix is the order the shell
sends in, not the core's attach path.

# Goal

A Trash from the editor while a pick is being attached ends with
"Note moved to trash" and its Undo on the screen beneath, and no
picture of the pick lost without a word.

# Acceptance Criteria

- The plan says which shape was taken and why (the default above,
  open to veto).
- A widget test holds a pick's attach (a withholding fake), trashes
  from the more sheet, and sees the notice with Undo still showing
  after the pick has answered, including a pick with one picture the
  core refuses as too large. Red at the base.
- No picture of the pick is dropped without either landing on the
  note or being said (said before the notice replaces it).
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
