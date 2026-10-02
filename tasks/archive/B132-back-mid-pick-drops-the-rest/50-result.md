# Result — B132

Branch `fix/B132-back-mid-pick-drops-the-rest`, rebased onto d172a3a
(main after B115 and B050; core files and `doc/architecture/sync-loop.md`
only). Tip **417cf6b**, three commits:

```text
c598573 fix(editor): let back wait for the pictures a pick brought in
98400c0 fix(editor): take nothing more from the person once back is held
417cf6b doc(editor): say that back waits for the pick the person made   (Closes B132)
```

## Commit

Already committed on the task branch (the lead's instruction); the
messages, for the record:

```text
fix(editor): let back wait for the pictures a pick brought in

Back pressed after the system picker closed, or between two attaches,
closed the editor under the pick: every picture not yet sent met a
closed editor, threw StateError, was logged severe and was lost, and
the sentence was dropped because the screen had gone.

The pick now holds the editor's way out from the ask to its last
answer, a bar shows under the app bar while it does, and what it could
not attach is said through the messenger taken before the pick. A
picture the note stopped taking is its own type, neither said nor
logged severe. The picture tests' core answers in the bridge's order
and refuses an edit after CloseNote, as the core does.
```

```text
fix(editor): take nothing more from the person once back is held

Back held by a pick kept the route up and looked live: text typed then
showed in the field and was dropped, a colour or a label was sent and
never drawn, and the more sheet's Delete closed the session under the
rest of the pick, all without a word.

The editor now says it is finishing the moment the way out begins; the
screen lets go of the keyboard, makes the fields and rows read-only,
closes the strip, greys the bars, offers no more sheet and opens no
viewer. A test pins that a picture asked for while a new note is read
on the way out is not taken.
```

```text
doc(editor): say that back waits for the pick the person made

The editor's page states the rule beside the way out it changes, what
the screen stops taking while it waits, and binds it to the three files
that keep it; the section on a new note's pictures says the read waits
for the pick, not only the picture in flight. The pictures page names
the loop's not-taken outcome and the bar. B131, cancelled into this
task, is covered by the same rule.

Closes B132
```

## Summary

A pick is now something the editor's way out waits for. `addPictures`
takes the `ScaffoldMessenger` first, asks `OpenNoteEditor.holdLeaveFor`
to hold the way out for the whole pick (ask, decode, every attach, the
sentence) and releases it in `finally`; a refused hold (the way out has
begun, or the note takes no edits) starts no pick. `leave()` with a
pick held and the note not gone marks the screen finishing, waits for
every held pick and picture operation, then takes its usual path; with
no pick held it sends exactly what it sent before. A picture the note
does not take — no edits, `CloseNote` sent, or finishing with no pick
held — throws `NoteTakesNoPictures` instead of `StateError`, which
`attachPictures` neither counts, says nor logs. A picture answered
while finishing asks for no read. The editor shows a 4dp
`LinearProgressIndicator` in `AppBar.bottom` while a pick is held.

**Once the way out has begun the screen takes nothing more.**
`OpenNoteEditor.finishing` is true from the moment `leave()` (or the
trash, or a delete forever) begins, and `leave()` notifies it at once.
While back is held by a pick, the screen:
- lets go of the keyboard and closes the formatting strip;
- makes the title, the body, the rows, the checklist menu and the chips
  read-only;
- greys the app bar's pills and the bottom bar;
- does not offer the more sheet, so Delete and Restore are unreachable;
- opens no picture viewer.

Without this, a keystroke typed then would be dropped silently, a
control's write would never be drawn, and a Delete would close the
session under the rest of the pick.

## Changes

```yaml
mobile/lib/notes/pictures/attach_pictures.dart:
  NoteTakesNoPictures (the attach callback's one expected throw);
  _attachOne answers it as nothing to say
mobile/lib/notes/editor/open_note_editor.dart:
  _picks, bringingPicturesIn, finishing, holdLeaveFor(pick) -> bool,
  _released; leave() notifies finishing, then waits (_picksAnswered)
  when a pick is held and the note is not gone; _picture gated by
  _takesPictures and throws the new type; no refresh after a picture
  answered while finishing; docs
mobile/lib/notes/editor/note_pictures.dart:
  addPictures holds the way out around _bringIn; every sentence through
  the messenger taken before the first await; _say takes the messenger
mobile/lib/notes/editor/note_editor_screen.dart:
  AppBar.bottom: _BringingPicturesIn while a pick is held; _editable
  (acceptsEdits && !finishing) drives every field and control;
  _followTheWayOut unfocuses and closes the strip; no viewer and no
  RaiseKeyboardOnTap while finishing; dispose drops that listener first
mobile/lib/notes/editor/widgets/editor_bottom_bar.dart:
  finishing: the more sheet is not offered
mobile/test/notes/editor/note_pictures_test.dart:
  _InOrder (bridge order over the shared fake, an attach can be held at
  its turn), _Note refuses Edit after CloseNote, refusesEveryAttach,
  refusesAttachNumbered; _Picker can hold its answer; group "back while
  a pick is out waits for the pick" (14 tests)
mobile/test/notes/editor/open_note_editor_test.dart:
  group "leaving waits for a pick the screen holds" (8 tests)
mobile/test/notes/pictures/attach_pictures_test.dart:
  the not-taken throw: not counted, not logged, the next still tried
mobile/doc/architecture/editor.md:
  new "Back waits for the pick the person made" (trap bound to
  open_note_editor.dart, note_pictures.dart and note_editor_screen.dart,
  SD, what the screen stops taking; Keep's behaviour marked as reported,
  not verified); B120's section renamed "... after the pick answers"
  and its body updated
mobile/doc/architecture/pictures.md:
  "Bringing a picture in": the not-taken outcome, the hold, the bar,
  the messenger
```

## Tests

```text
cd mobile && fvm dart format .     Formatted 215 files (0 changed)
cd mobile && fvm flutter analyze   No issues found!
cd mobile && fvm flutter test      01:26 +1568: All tests passed!  (base +1545; 23 new)
grep StateError('the note takes no edits')      nothing
grep context.mounted) _say(context, refusal)    nothing
git diff --stat d172a3a -- core/ mobile/packages/ frontend/ mobile/lib/core/   empty
cairn arch check                   10 findings (unused), all core notices, as at base
```

`git diff --stat e185e52 -- core/ ...` is not empty on the rebased tip.
It shows the core files of B115 and B050, which came with main. The
branch's own diff against d172a3a touches none of those paths.

`40-log.md` has the evidence for each step:
- red at e185e52, and green at the tip;
- the two mutations;
- review round 1: the two widget tests red at b78fd52, and the
  `_takesPictures` clause pinned by its own mutation.

B131's criteria, as tests:

- "an attach refused after a second back popped at once is still said
  over the screen underneath" — red at base, and the one test that
  fails when the messenger taken before the pick is dropped.
- "an attach sent before back and refused after it is said over the
  screen underneath" and "... answered after it is on the note, closed
  after it, and nothing is said" — green at base too: with the fake in
  the bridge's order the base's `CloseNote` queued behind the held
  attach, so the route was still mounted when it answered. They pin
  the order; they are not the red evidence.

**Frames:** `{keepclone}/screenshots/B132-b78fd52`
— `light-default.png`, `light-coral.png`, `dark-default.png`,
`dark-coral.png`: the editor with a pick held, the bar under the app
bar. Rendered by a widget test with the app's themes; the test font
draws every glyph as a box, so the text is blocks and the icons are
squares. The bar's colours are `LinearProgressIndicator`'s defaults
from the scheme (primary on a secondaryContainer track). The frames
show a pick held before back is pressed. The bar is unchanged since
b78fd52, so they were not rendered again.

**Emulator, for the next APK batch** (the core is main's; nothing Rust
changed), with three pictures in the emulator's gallery:

1. A note with words, Add image, pick three, back as soon as the
   picker closes: the bar shows, the route pops once they are on, the
   card shows three pictures, nothing said; `logcat` has no SEVERE
   `could not attach a picture`.
2. `+` for a new note, no words, the same: the card is kept with three
   pictures, no "Empty note discarded".
3. Guard: a new note, back at once: "Empty note discarded".
4. A note with words, Add image, pick three, back as soon as the picker
   closes, then try to type: the keyboard is gone and the field takes
   nothing, and More does nothing until the route pops.

## Documentation

`mobile/doc/architecture/editor.md` and `pictures.md` as above. Nothing
else describes the way out or the loop's outcomes.

## Deviations

- Commits were made on the task branch, as the lead asked; the
  repository's own rule is to propose them.
- Status was not moved and `roady task review` not run: the lead's.
- Each fix commit carries its tests with it rather than tests first:
  tests alone would be a red commit, because they do not compile
  without the new API.
- The plan's clause "the screen is finishing with no pick held" in
  `_picture` is kept, as the plan says. The review asked to pin it or
  drop it, and it is now pinned by a test.
- The plan did not foresee that the screen has to stop taking input
  while back is held. That is review round 1's fix.

## Findings

- **Mutation 1 leaves the wordless-new-note test green.** With the hold
  dropped from `leave()`, B120's own wait for the picture in flight plus
  the bridge's order still puts all three on in the fake (the read and
  `CloseNote` queue behind the next attach). The note-with-words tests,
  the picker-held test and the second-back test do fail; the new-note
  case is covered by the hold only where the picker has not answered.
- **The track on a dark coloured note** is the scheme's
  `secondaryContainer`, an olive against the dark coral
  (`dark-coral.png`). The maintainer picks from the frames; a
  `trackColor` of the note's control surface is the obvious other
  option.
- Boundary finding carried from the plan: a second back pops at once
  (`_left`), the pick finishes behind the pop and its sentence reaches
  the list; the session stays open until the pick answers, so a picker
  that never answers holds it open (pinned by a test).

## Follow-up

None filed.

## Device check

```yaml
date:    2026-09-27
by:      the lead's agent
build:   a debug build of main at dcb097b, APK sha256
         49ddb8285e58a70e77deacd39daff07c54d334b9d2cbab5806b97138aeb924b1
device:  emulator-5554
frames:  {keepclone}/screenshots/dcb097b
```

- **Step 1, a note with words: PASS.** The bar under the app bar, the
  controls greyed, the route pops once the pictures are on, three more
  on the card, nothing said, no SEVERE in logcat.
  Frames: `B132-1-back-waits.mp4`, `B132-1-bar.png`,
  `B132-1-card-six.png`.
- **Step 2, a new note with no words: PASS.** The card kept with three
  pictures, no "Empty note discarded".
  Frames: `B132-2-new-note-kept.mp4`, `B132-2-new-note-kept.png`.
- **Step 3, the guard: PASS.** "Empty note discarded".
  Frame: `B132-3-guard-discarded.png`.
- **Step 4, the locked way out: PASS.** Back, then `input text` and a
  More tap while the pick is held: no keyboard, no caret, the text
  unchanged ("A uv"), no sheet.
  Frames: `B132-4-locked-way-out.mp4`, `B132-4-locked.png`.
