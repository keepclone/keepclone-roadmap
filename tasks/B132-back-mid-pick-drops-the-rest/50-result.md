# Result — B132

Branch `fix/B132-back-mid-pick-drops-the-rest`, rebased onto 74b466f
(main after B115; core files only). Tip **b78fd52**, two commits:

```text
7f563c6 fix(editor): let back wait for the pictures a pick brought in
b78fd52 doc(editor): say that back waits for the pick the person made   (Closes B132)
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
doc(editor): say that back waits for the pick the person made

The editor's page states the rule beside the way out it changes, and
binds it to the two files that keep it; the section on a new note's
pictures says the read waits for the pick, not only the picture in
flight. The pictures page names the loop's not-taken outcome and the
bar. B131, cancelled into this task, is covered by the same rule.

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

## Changes

```yaml
mobile/lib/notes/pictures/attach_pictures.dart:
  NoteTakesNoPictures (the attach callback's one expected throw);
  _attachOne answers it as nothing to say
mobile/lib/notes/editor/open_note_editor.dart:
  _picks, bringingPicturesIn, holdLeaveFor(pick) -> bool, _released;
  leave() waits (_picksAnswered) when a pick is held and the note is
  not gone; _picture gated by _takesPictures and throws the new type;
  no refresh after a picture answered while finishing; docs
mobile/lib/notes/editor/note_pictures.dart:
  addPictures holds the way out around _bringIn; every sentence through
  the messenger taken before the first await; _say takes the messenger
mobile/lib/notes/editor/note_editor_screen.dart:
  AppBar.bottom: _BringingPicturesIn while a pick is held
mobile/test/notes/editor/note_pictures_test.dart:
  _InOrder (bridge order over the shared fake, an attach can be held at
  its turn), _Note refuses Edit after CloseNote, refusesEveryAttach,
  refusesAttachNumbered; _Picker can hold its answer; group "back while
  a pick is out waits for the pick" (12 tests)
mobile/test/notes/editor/open_note_editor_test.dart:
  group "leaving waits for a pick the screen holds" (6 tests)
mobile/test/notes/pictures/attach_pictures_test.dart:
  the not-taken throw: not counted, not logged, the next still tried
mobile/doc/architecture/editor.md:
  new "Back waits for the pick the person made" (trap bound to
  open_note_editor.dart and note_pictures.dart, SD); B120's section
  renamed "... after the pick answers" and its body updated
mobile/doc/architecture/pictures.md:
  "Bringing a picture in": the not-taken outcome, the hold, the bar,
  the messenger
```

## Tests

```text
cd mobile && fvm dart format .     Formatted 215 files (0 changed)
cd mobile && fvm flutter analyze   No issues found!
cd mobile && fvm flutter test      01:53 +1564: All tests passed!  (base +1545; 19 new)
grep StateError('the note takes no edits')      nothing
grep context.mounted) _say(context, refusal)    nothing
git diff --stat 74b466f -- core/ mobile/packages/ frontend/ mobile/lib/core/   empty
cairn arch check                   10 findings (unused), all core notices, as at base
```

`git diff --stat e185e52 -- core/ ...` is not empty on the rebased tip:
it shows B115's six core files, which came with 74b466f. The branch's
own diff against its base touches none of those paths.

Red at e185e52, green at the tip, and the two mutations: `40-log.md`.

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
from the scheme (primary on a secondaryContainer track).

**Emulator, for the next APK batch** (the core is main's; nothing Rust
changed), with three pictures in the emulator's gallery:

1. A note with words, Add image, pick three, back as soon as the
   picker closes: the bar shows, the route pops once they are on, the
   card shows three pictures, nothing said; `logcat` has no SEVERE
   `could not attach a picture`.
2. `+` for a new note, no words, the same: the card is kept with three
   pictures, no "Empty note discarded".
3. Guard: a new note, back at once: "Empty note discarded".

## Documentation

`mobile/doc/architecture/editor.md` and `pictures.md` as above. Nothing
else describes the way out or the loop's outcomes.

## Deviations

- Commits were made on the task branch, as the lead asked; the
  repository's own rule is to propose them.
- Status was not moved and `roady task review` not run: the lead's.
- One commit carries the fix and its tests together rather than tests
  first: tests alone would be a red commit (two files do not compile
  without the new API).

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
