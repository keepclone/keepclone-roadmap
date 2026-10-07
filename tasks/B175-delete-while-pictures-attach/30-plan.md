# Plan: B175 — keep the trash's Undo when a note is deleted while its pictures attach

## Open to veto

| Question | Default | Why | Alternative |
| --- | --- | --- | --- |
| The shape | The editor's Trash (and Delete forever: one path, `_leaving`) waits for a held pick before it closes the session, as `leave()` does since `B132` | `editor.md`, "Back waits for the pick the person made", already names "a Delete that closes the session under the rest of the pick" as what a held way out must not do; `finishing` is documented as "back, or the trash or a delete forever"; every picture that can go on goes on, and Undo brings them back | (a) Grey More while a pick is out: simplest, but takes Labels and Delete away for the decode and attach, and a stuck picker greys it for good. (b) The pick says nothing once trashed: pictures lost without a word |
| The pick's own sentence (a picture refused too large, or one the decoder cannot read) | Said first, then replaced by "Note moved to trash" with Undo | The notice and its Undo are what the person needs after a trash; the editor's messenger replaces sentence by sentence everywhere | Queue the pick's sentence after the notice: it would land over the list, about a note already in the trash |
| A picker that never answers | Holds the Trash, as it holds back; back still pops, and the Trash is sent when the pick answers | `B132`'s accepted risk, kept the same for both ways out | A timeout: a new rule nobody asked for |

## Analysis (at 688e613c)

```yaml
mobile/lib/notes/editor/widgets/editor_bottom_bar.dart:
  157  More enabled while a pick is out (finishing is only _left)
mobile/lib/notes/editor/open_note_editor.dart:
  396  bringingPicturesIn => _picks.isNotEmpty; 403 finishing => _left
  412-424 holdLeaveFor; 444-470 leave(): waits for _picksAnswered (479-483)
  1902 trashIt, 1904 deleteForever -> _leaving (1908-1914): sets _left,
       _closeSession(), then the act - no wait, no _notify
  2088-2089 _takesPictures: false once _sessionClosed -> the next attach
       throws NoteTakesNoPictures (said nothing)
mobile/lib/notes/editor/note_editor_screen.dart:
  849-879 _trash: the question, trashIt, the pop, _sayMovedToTrash
mobile/lib/notes/editor/note_pictures.dart:
  143-162 addPictures: holds the way out; sentence over the messenger
          taken first (202)
mobile/lib/notes/pictures/attach_pictures.dart:
  65-79 _attachOne: an undecodable picture is counted with no attach
```

Still real: a Trash mid-pick drops the pictures not yet sent without
a word, and an attach refused in flight, or an undecodable picture,
replaces the notice and its Undo. No other task covers it. The core's
attach path is not involved: the fix is the order the shell sends in.

## Implementation strategy

`_leaving` takes `leave()`'s shape: set `_left` and notify (the screen
locks and shows `finishing` while it waits); unless the note is gone,
with a pick held, mark the screen closed and await `_picksAnswered`;
then `_closeSession()` and the act. `_trash` is unchanged: it pops
and says the notice after `trashIt` answers, which is now after the
pick.

## Files to modify

```yaml
mobile/lib/notes/editor/open_note_editor.dart: _leaving
mobile/test/notes/editor/note_pictures_test.dart: a new group beside
  "back while a pick is out waits for the pick" (_InOrder holds attaches
  and keeps the bridge's one-at-a-time order)
mobile/doc/architecture/editor.md: "Back waits for the pick the person
  made" (keep the heading: pictures.md:67 links to it) and the Delete
  section's table
```

## Task checklist

1. Red first: a pick of three, the first attach held, Delete and its
   question answered, then release.
2. Change `_leaving`.
3. Tests for the claims below; doc; toolbox rows.

Claims the tests must prove (the fake refuses an attach once
`CloseNote` was sent and a `Note` read once no session holds the note,
as the core does):

- Trash while the first of three attaches is held: all three pictures
  are on the note before `CloseNote`, then one `Trash`; the screen
  beneath shows "Note moved to trash" with Undo. Red at the base.
- The same with one picture refused too large: the notice with Undo is
  what shows once everything has answered.
- The same with a picture the decoder cannot read.
- While the Trash waits, the editor takes no edit and offers no sheet
  (`finishing`).
- Back pressed while the Trash waits on the pick: the route pops once,
  and the notice still follows the trash.
- Undo after such a trash brings the note back (one `Restore`).

## Boundaries

- Do not change `leave()`, `_asked` or `_closeSession` (`B141`, `B153`
  change them); only `_leaving`.
- Do not grey More during a pick, and do not change `addPictures` or
  `attachPictures`.
- Do not change the core's attach path: no core or message change;
  mobile only.
- Shared files: `open_note_editor.dart` `_leaving` is also changed by
  `B153` (a stopped core on the ways out); `editor.md`'s pick and Delete
  sections (`B154`, `B174` add lines there). Rebase on whichever lands
  first.

## Definition of done

```sh
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
cairn arch check
```

No device step required: the window is the decode and the attaches,
which `_InOrder` holds. If the lead runs a device batch: pick three
large pictures, Delete during the bar, Undo, and see all three back.

Assumptions to check before the first edit:

- `_leaving` has two callers, `trashIt` and `deleteForever`.
- No test depends on `_leaving` not notifying.

## Risks

- A trashed note whose picks are still out can only be Delete forever's
  case through the trash's sheet; it then waits too, harmlessly, since a
  trashed note takes no picture (`NoteTakesNoPictures`).
- A gone close during the wait pops first; `_trash` already returns on
  `_closingGone`.
