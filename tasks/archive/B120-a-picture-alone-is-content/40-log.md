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

## Round 2 — review rejected: the read after CloseNote is always refused

**The blocker (the review's finding, confirmed in the source).** The
round-1 read was sent after `CloseNote`. The real core refuses it:
`read_note` (core/crates/keepclone-core/src/application/editor.rs:
111-113) goes through `absorb_unseen` → `take_text_changes`, which
answers `NoteNotOpen` when no session holds the note; `messages.rs`'s
`Command::Note` says so ("a note no session holds is
Failure::NoteNotOpen"), and the core's own test asserts it. In the app
that refusal landed in `on CoreRefused { return false; }`: every empty
new note was kept and "Empty note discarded" never showed — a
regression of F006 that the fakes hid, since `_Core`, `FakeCoreClient`
and `_Note` answered any read.

**The plan's premise was wrong.** Its Analysis (item 3) and Risks read
`application_editor.rs:208-209` ("A note no session holds answers 0")
as "a read after CloseNote answers". Those lines are the test's
`current_view` helper, which folds a refusal into 0; they say nothing of
a read succeeding. The Risks sentence "the read after CloseNote answers
view 0 … If the core ever refuses it, the refusal path keeps the note —
the safe side" is therefore false: the core always refuses it, and the
"safe side" discarded nothing, ever.

**Boundary revised (the lead's call).** "CloseNote stays on the bridge
before leave()'s first await" rested on that premise and on `dispose`
setting the only flag `_closeSession` read. It becomes: **CloseNote is
sent by leave() exactly once, whatever dispose sets.** Shape now:

```yaml
leave():
  _left; not a new note with no words -> _closeSession(), false
    (today's path: CloseNote at once, nothing else)
  otherwise:
    _closed = true            # synchronously: no new _picture, no draw
    wait _picturesInFlight
    Note read, session still open
    _closeSession()           # CloseNote, once, by _sessionClosed
    trash when the read held no attachment
_closeSession(): sets _closed; sends CloseNote only if _sessionClosed
  was unset — its own flag, which dispose never sets
_holdsNoPicture(): CoreRefused -> keep, silent (a purge elsewhere, a
  restart's dropped session); any other failure -> keep, logged SEVERE
  through Logger('OpenNoteEditor') with the error (its toString names
  the cases only), not thrown — thrown, it would also skip CloseNote
```

The round-1 `_trouble = went` on the way out is gone: nothing read it
and the screen pops. It is logged instead (T078's pattern).

**Fakes refuse like the core.** `_Core` (open_note_editor_test.dart)
and `_Note` (note_pictures_test.dart) now refuse `Note` with
`Failure.noteNotOpen` while no session holds the note (after
`CloseNote`, before `OpenNote`). `test/support/` untouched.

### Red-first: the core-like fakes against the round-1 editor

The round-1 `open_note_editor.dart` checked out from `d2ecf6f`, the
round-2 tests in place:

```text
open_note_editor_test.dart: the session is closed exactly once, whatever ends the screen leaving twice closes it once and discards once [E]
  Expected: true
  Actual: <false>
open_note_editor_test.dart: an empty note this screen made is discarded on the way out [E]
  Expected: true
  Actual: <false>
open_note_editor_test.dart: a picture keeps a new note on the way out a read answered otherwise on the way out trashes nothing, and is kept as trouble rather than thrown [E]
  Expected: a Object? that:
  Actual: <null>
note_pictures_test.dart: backing out of a note this screen made one given nothing is discarded, and says so [E]
  Expected: <1>  Actual: <0>
note_pictures_test.dart: backing out of a note this screen made one whose only picture was deleted is discarded, and says so [E]
  Expected: <1>  Actual: <0>
Some tests failed. (+76 -5)
```

The review's three, plus the two screen guards, which the round-1
`_Note` had kept green.

### Tests re-aimed

```yaml
test 6: "while an attach is unanswered nothing is read and nothing
  closed; then the note is read, and closed after" — nothing sent by
  leave while held; after release the last command is CloseNote, a Note
  read is among them, CloseNote once. (The attach's own refresh also
  reads after the answer; boundary: refresh unchanged, so the test does
  not pin the exact sequence.)
test 7 (both): "... sends only CloseNote" — the commands leave sends
  are exactly [CloseNote].
test 9: "CloseNote is sent by leave exactly once, whatever dispose sets
  while it reads".
the trouble test: "a read answered otherwise on the way out trashes
  nothing, and is logged by its case rather than thrown" — one SEVERE
  record from OpenNoteEditor carrying CoreAnsweredOtherwise; CloseNote
  still sent once.
```

### Mutations on the round-2 tree (each alone, reverted)

```text
R1 read after CloseNote (the round-1 order):
  leaving twice closes it once and discards once [E]  Expected: true Actual: <false>
  an empty note this screen made is discarded on the way out [E]  Expected: true Actual: <false>
  while an attach is unanswered nothing is read and nothing closed ... [E]
    Expected: an empty iterable  Actual: [Command.closeNote(noteId: note-1)]
  a read answered otherwise ... logged by its case rather than thrown [E]
  note_pictures: one given nothing is discarded, and says so [E]  Expected: <1> Actual: <0>
  note_pictures: one whose only picture was deleted is discarded, and says so [E]
R2 drop the wait:
  while an attach is unanswered nothing is read and nothing closed ... [E]
    Expected: an empty iterable
    Actual: [Command.note(noteId: note-1), Command.closeNote(noteId: note-1)]
R3 a flag dispose sets suppresses CloseNote (`if (_disposed) return;`
   at the top of _closeSession):
  CloseNote is sent by leave exactly once, whatever dispose sets while it reads [E]
    Expected: <1>  Actual: <0>
R4 let a non-refusal escape (no `on Object` clause):
  a read answered otherwise ... logged by its case rather than thrown [E]
    CoreAnsweredOtherwise(Command_Note -> Reply_Done)
```

Round-1's M1–M5, M7, M8 target code that did not change shape (the
picture half, the delivery rule, the refusal, who pays the read); their
tests are unchanged except test 7's assertion, re-run under M7 (read on
every leave) on the round-2 tree:

```text
leaving a new note with words sends only CloseNote [E]
  Expected: ['CloseNote']  Actual: ('Note', 'CloseNote')
leaving an empty note this screen did not make sends only CloseNote [E]
  Expected: ['CloseNote']  Actual: ('Note', 'CloseNote')
```

### The screen's dispose comment (boundary revised, the lead's ruling)

`note_editor_screen.dart:139-140` said "`leave` puts CloseNote on the
bridge before its first await"; round 2 made that false for a new note
with no words. It was first left alone as outside the boundary. The
lead ruled: a comment this change made false falls under "keep docs
true in the same pass", which outranks the boundary — the boundary was
about the screen's behaviour. The comment now says `leave` ends the
session with exactly one `CloseNote` whatever `_editor.dispose` sets,
for a new note with no words after it has read the note. Nothing else
in the file changed. The gate's diff line is split accordingly (the
last section).

### Rebased onto c8c60b3

`main` moved (B107: mobile/lib/sync and core, no editor file).
`git rebase c8c60b3`: "Successfully rebased", no conflict.

### Done gate, round 2 (final tree)

```text
cd mobile && fvm dart format .     Formatted 212 files (0 changed) in 1.04 seconds.
cd mobile && fvm flutter analyze   No issues found! (ran in 2.4s)
cd mobile && fvm flutter test      01:03 +1470: All tests passed!
cd mobile && fvm flutter test test/notes/editor/note_pictures_test.dart
  test/notes/editor/open_note_editor_test.dart     All tests passed!
  backing out of a note this screen made one given a picture and no words is kept, and says nothing
  backing out of a note this screen made one given nothing is discarded, and says so
  backing out of a note this screen made one whose only picture was deleted is discarded, and says so
  a picture keeps a new note on the way out a picture not delivered (owed) keeps it
  a picture keeps a new note on the way out a picture not delivered (tooLarge) keeps it
  a picture keeps a new note on the way out back while the attach is unanswered keeps it once the answer lands
  a picture keeps a new note on the way out while an attach is unanswered nothing is read and nothing closed; then the note is read, and closed after
  a picture keeps a new note on the way out leaving a new note with words sends only CloseNote
  a picture keeps a new note on the way out leaving an empty note this screen did not make sends only CloseNote
  a picture keeps a new note on the way out a read the core refuses on the way out trashes nothing
  a picture keeps a new note on the way out a read answered otherwise on the way out trashes nothing, and is logged by its case rather than thrown
  a picture keeps a new note on the way out CloseNote is sent by leave exactly once, whatever dispose sets while it reads
git diff --stat 0cddf6b -- core/ mobile/packages/
  mobile/lib/notes/editor/note_editor_screen.dart frontend/   (empty)
grep -n "_shown.isEmpty && _shownTitle.isEmpty" mobile/lib/notes/editor/open_note_editor.dart
  279:  bool get _holdsNoWords => _shown.isEmpty && _shownTitle.isEmpty;
cairn context mobile/lib/notes/editor/open_note_editor.dart (traps):
  A session is closed by leaving, and by nothing else
  A new note's pictures are read before it is closed, after the one in flight answers
```

### Done gate after the comment fix and the rebase onto c8c60b3

```text
cd mobile && fvm dart format .     Formatted 214 files (0 changed) in 1.50 seconds.
cd mobile && fvm flutter analyze   No issues found! (ran in 6.7s)
cd mobile && fvm flutter test      01:02 +1481: All tests passed!
git diff --stat c8c60b3 -- core/ mobile/packages/ frontend/     (empty)
git diff --stat 0cddf6b -- core/ mobile/packages/ frontend/
  11 files, all B107's (core/..., mobile/packages/keepclone_core/...),
  landed on main between the two bases; none from this branch
git diff c8c60b3 -- mobile/lib/notes/editor/note_editor_screen.dart
  one hunk, @@ -136,8 +136,9 @@, the dispose comment only:
  -    // `leave` puts CloseNote on the bridge before its first await, so
  -    // the session ends even though nothing here can wait for it.
  +    // `leave` ends the session with exactly one CloseNote whatever
  +    // `_editor.dispose` sets — for a new note with no words, after it
  +    // has read the note — so nothing here has to wait for it.
```

The `0cddf6b` diff line the lead named is no longer empty after the
rebase: B107's core and bindings landed on main between the two bases.
The same check against the new base, `c8c60b3`, is empty.
