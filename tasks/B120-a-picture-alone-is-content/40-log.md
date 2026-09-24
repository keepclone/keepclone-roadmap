# Log — B120

Branch `fix/B120-a-picture-alone-is-content`, cut from `main` at
`0cddf6b`.

## Baseline (0cddf6b, before the first edit)

```text
fvm dart format .      Formatted 212 files (0 changed) in 2.22 seconds.
fvm flutter analyze    No issues found! (ran in 14.7s)
fvm flutter test       01:23 +1458: All tests passed!
git diff --stat 0cddf6b -- core/ mobile/packages/
  mobile/lib/notes/editor/note_editor_screen.dart frontend/
                       (empty)
grep -n "_shown.isEmpty && _shownTitle.isEmpty" open_note_editor.dart
                       244:    final discarding = justCreated && _shown.isEmpty && _shownTitle.isEmpty;
```

The grep line's baseline hit is in `leave()`, not in a getter, which is
what the change is to move; not a preparation defect.

## Tests first, red at 0cddf6b

The nine claims of the plan's table, written before the change and run
against the unchanged editor:

```text
open_note_editor_test.dart: a picture keeps a new note on the way out a picture not delivered (owed) keeps it [E]
  Expected: false
  Actual: <true>
open_note_editor_test.dart: a picture keeps a new note on the way out a picture not delivered (tooLarge) keeps it [E]
  Expected: false
  Actual: <true>
open_note_editor_test.dart: a picture keeps a new note on the way out back while the attach is unanswered keeps it once the answer lands [E]
  Expected: false
  Actual: <true>
open_note_editor_test.dart: a picture keeps a new note on the way out a read the core refuses on the way out trashes nothing [E]
  Expected: false
  Actual: <true>
note_pictures_test.dart: backing out of a note this screen made one given a picture and no words is kept, and says nothing [E]
  Expected: <0>
  Actual: <1>
Some tests failed.   (+75 -5)
```

Green at 0cddf6b, as the plan expects of its guards: "one given
nothing", "one whose only picture was deleted", the two "reads nothing
after closing", "disposed with an attach in flight still closes the
session, once" — and "no read is sent beside CloseNote while an attach
is unanswered", which today holds trivially (no read at all).

**Test 6 corrected.** As first written it also asserted that exactly one
`Note` read follows `CloseNote` after the release. That was green at
0cddf6b for the wrong reason: `_picture`'s own `refresh()` sends a read
after the attach answers, before its `_closed` gate — so "a read follows
the release" says nothing about `leave()`. The test now asserts only
the half that can fail: while the attach is held, `CloseNote` is sent
once and no `Note` read follows it. That the decision comes from a read
after the answer is test 5's claim (kept once released).

## Mutations (each applied alone to the finished change, then reverted)

```text
M1 restore the text-only rule (`if (!wordless)`):
  owed keeps it [E] / tooLarge keeps it [E] / back while the attach is
  unanswered ... [E] / a read the core refuses ... [E] /
  note_pictures: one given a picture and no words is kept ... [E]
  Some tests failed. (+75 -5)
M2 keep every new note (`if (true || ...)`):
  leaving twice closes it once and discards once [E]
  an empty note this screen made is discarded on the way out [E]
  note_pictures: one given nothing is discarded, and says so [E]
  note_pictures: one whose only picture was deleted is discarded, and says so [E]
M3 keep a note that was ever given a picture (a flag set in _picture):
  note_pictures: one whose only picture was deleted is discarded, and says so [E]
M4 count only Delivery.delivered:
  a picture not delivered (owed) keeps it [E]
  a picture not delivered (tooLarge) keeps it [E]
  note_pictures: one given a picture and no words is kept ... [E]
  (the screen fake attaches as owed)
M5 decide from the attachments getter (no wait, no read):
  back while the attach is unanswered keeps it once the answer lands [E]
  a read the core refuses on the way out trashes nothing [E]
M6 drop the wait (read sent beside CloseNote):
  no read is sent beside CloseNote while an attach is unanswered [E]
    Expected: <0>  Actual: <1>
M7 read on every leave:
  leaving a new note with words reads nothing after closing [E]
    Expected: <0>  Actual: <1>
  leaving an empty note this screen did not make reads nothing after closing [E]
    Expected: <0>  Actual: <1>
M8 treat a refused read as "no pictures":
  a read the core refuses on the way out trashes nothing [E]
    Expected: false  Actual: <true>
M9 wait for the pictures above _closeSession():
  no read is sent beside CloseNote while an attach is unanswered [E]
    Expected: <1>  Actual: <0>
  a screen disposed with an attach in flight still closes the session, once [E]
    Expected: <1>  Actual: <0>
```

M6 leaves test 5 green, as the plan's rejected-shapes table predicts of
the fake: `FakeCoreClient` applies an edit when it is sent and the
held-answer wrapper only delays its delivery, so a read beside
`CloseNote` already sees the picture. Test 6 is the one that holds the
wait.

## Deviation: a read answered with no note keeps it, and does not throw

The first full run after the change failed four tests in
`test/notes/list/notes_list_screen_test.dart` ("the plus makes a note
and opens the editor on it", "the list asks for nothing while a route
is on top of it", "and is fresh when that route is left", "a label
trashed elsewhere while a note is open sends its view home on return"):

```text
The following CoreAnsweredOtherwise was thrown running a test:
CoreAnsweredOtherwise(Command_Note -> Reply_Done)
#1      OpenNoteEditor._holdsNoPicture (open_note_editor.dart:278:15)
#2      OpenNoteEditor.leave (open_note_editor.dart:255:23)
01:05 +1465 -4: Some tests failed.
```

That list fake answers every unnamed command `Reply.done()`, `Note`
included. The plan covered a refused read (V3) and not a read that
throws anything else. Letting it escape `leave()` would leave the
screen's `_leave` without its pop in the shipped app too — the route
stuck on a broken core. So `_holdsNoPicture` keeps the note on any
failure: a `CoreRefused` says nothing (V3 as written), anything else is
kept as `trouble`, as `open()` keeps it. That is V3 extended in its own
direction — the safe side the plan's Risks name — and not a new
default; the list tests stay unedited. Flagged for the lead.

One more test holds it — "a read answered otherwise on the way out
trashes nothing, and is kept as trouble rather than thrown" — red under
M10 (the `on Object` clause removed):

```text
a read answered otherwise on the way out trashes nothing, and is kept as trouble rather than thrown [E]
  CoreAnsweredOtherwise(Command_Note -> Reply_Done)
  package:keepclone/core/core_client.dart 95:7  CoreCall.reading
```

Those four list tests previously saw their new note trashed on the way
out (the fake answers `Trash` too) and asserted nothing about it; they
now see it kept, and still assert nothing about it.

`_Holding` was already in `open_note_editor_test.dart` (a decorator
over the shared fake); the new tests use it as it stands. `_Core` gained
attachments (an attach puts one on with a chosen delivery, a remove
takes it off), a refusal for `Note` reads, and a reply no read can
have. `test/support/` untouched.

## Done gate (final tree)

```text
cd mobile && fvm dart format .     Formatted 212 files (0 changed) in 1.82 seconds.
cd mobile && fvm flutter analyze   No issues found! (ran in 4.4s)
cd mobile && fvm flutter test      01:17 +1470: All tests passed!   (baseline +1458; 12 new)
cd mobile && fvm flutter test test/notes/editor/note_pictures_test.dart
  test/notes/editor/open_note_editor_test.dart     All tests passed!
  backing out of a note this screen made one given a picture and no words is kept, and says nothing
  backing out of a note this screen made one given nothing is discarded, and says so
  backing out of a note this screen made one whose only picture was deleted is discarded, and says so
  a picture keeps a new note on the way out a picture not delivered (owed) keeps it
  a picture keeps a new note on the way out a picture not delivered (tooLarge) keeps it
  a picture keeps a new note on the way out back while the attach is unanswered keeps it once the answer lands
  a picture keeps a new note on the way out no read is sent beside CloseNote while an attach is unanswered
  a picture keeps a new note on the way out leaving a new note with words reads nothing after closing
  a picture keeps a new note on the way out leaving an empty note this screen did not make reads nothing after closing
  a picture keeps a new note on the way out a read the core refuses on the way out trashes nothing
  a picture keeps a new note on the way out a read answered otherwise on the way out trashes nothing, and is kept as trouble rather than thrown
  a picture keeps a new note on the way out a screen disposed with an attach in flight still closes the session, once
git diff --stat 0cddf6b -- core/ mobile/packages/
  mobile/lib/notes/editor/note_editor_screen.dart frontend/   (empty)
grep -n "_shown.isEmpty && _shownTitle.isEmpty" mobile/lib/notes/editor/open_note_editor.dart
  263:  bool get _holdsNoWords => _shown.isEmpty && _shownTitle.isEmpty;
```

Emulator walk not run: no core `.so` in this worktree and both cargo
targets are held; written in `50-result.md` for the next APK batch.
