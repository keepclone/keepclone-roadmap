# Result: B128

## Commit

```text
fix(editor): say "empty note discarded" at once, over any message up

The app's messenger is shared by the list and the editor. The discard,
and the label sheet's failed read, were queued behind whatever sentence
was up, so leaving an empty note made in a label's view whose label
was refused said the discard up to four seconds later, on the list.
Both now replace the sentence on screen, as every other sentence in
the editor and the list already does, and as Keep's snackbars do.

Closes B128
```

## Summary

Two calls in `note_editor_screen.dart` showed a snackbar without
removing the current one first:

- `_leave`, on a discard: now `removeCurrentSnackBar()` then
  `showSnackBar(...)` on the messenger it already takes before it waits
  (V1). It still takes the messenger, navigator and route first, and
  still pops only while its route is current.
- `_openLabels`, on a failed label read: now `_say(unread)` (V3). The
  `mounted` check before it stays.

A pick that leaves a new note empty, with back pressed during it, now
says the discard as soon as the core has answered the read, `CloseNote`
and the trash that follow the pick (V2). The pick's sentence shows for
as long as those three calls take, and is then replaced. This is the
order the Delete path already had.

Under a lead: the lead runs `roady task start` and `roady task review`,
and commits the store. This session committed the code on the task
branch with the lead's permission.

## Acceptance Criteria

```yaml
discard replaces the current snackbar:
  evidence: the list test and the two pick tests below. Each has a
    sentence on screen when the discard is said, and asserts the
    discard is shown and the other sentence is gone, with no time
    pumped between.

list widget test, seen red first:
  test: notes_list_new_note_test.dart, group "a label the core will
    not put on", "refused, then back with nothing written: the
    discard replaces the refusal at once"
  red at the old code: line 437,
    expect(find.text('Empty note discarded'), findsOneWidget)
    -> Found 0 widgets with text "Empty note discarded"
  green with the change: passes

editor label read replaces the current snackbar, seen red first:
  test: note_editor_screen_test.dart, group "the label sheet over the
    open note", "a read that fails replaces the sentence on screen at
    once". A snackbar is put up on the app's messenger first, standing
    in for one the list said.
  red at the old code: line 1325,
    expect(find.text('said before'), findsNothing)
    -> Found 1 widget with text "said before"
  green with the change: passes

pick that leaves a new note empty, back during it:
  tests: note_pictures_test.dart, group "back while a pick is out waits
    for the pick", both re-asserted (V2):
    - "... all refused is discarded, and says so" renamed
      "... and says so at once"
    - "... the pick and the discard are both said" renamed
      "... the discard is said at once" (the discard no longer waits
      out the pick's sentence, so "both are said" was false)
  old assertion (both): pick sentence findsOneWidget; pump 5 s;
    'Empty note discarded' findsOneWidget
  new assertion (both): no wait; 'Empty note discarded'
    findsOneWidget; '3 pictures are too large to attach.' findsNothing.
    The second keeps its checks: one trash, one CloseNote, list shown.
  red at the old code: lines 1149 and 1172,
    expect(find.text('Empty note discarded'), findsOneWidget)
    -> Found 0 widgets
  what the person sees: the pick's sentence is on screen while the
    core answers the read, CloseNote and the trash after the pick;
    then the discard replaces it. The test's fake core answers at
    once, so the tests do not see that window; review round 1 held
    the trash and saw the sentence drawn.
  doc: mobile/doc/architecture/editor.md, "Back waits for the pick the
    person made", the bullet on the second back now says the discard
    replaces the pick's sentence as soon as the core has answered,
    after one back or two.

analyze and test clean:
  fvm flutter analyze: No issues found
  fvm flutter test: All tests passed, 2245
```

## Changes

```yaml
mobile/lib/notes/editor/note_editor_screen.dart:
  _leave: the discard removes the current snackbar first; its doc
    comment says why (the messenger is the app's)
  _openLabels: the failed-read branch goes through _say
mobile/test/notes/list/notes_list_new_note_test.dart: one test
mobile/test/notes/editor/note_editor_screen_test.dart: one test
mobile/test/notes/editor/note_pictures_test.dart: two tests
  re-asserted and renamed
mobile/doc/architecture/editor.md:
  "A second back during that wait pops at once": the discard replaces
    the sentence on screen, and why
  "Back waits for the pick the person made": the bullet on the pick's
    sentence and the discard
```

## Tests

```yaml
fvm dart format .: one file reformatted (the new list test), then clean
fvm flutter analyze: No issues found
fvm flutter test: All tests passed, 2245
red run (three changed files, old code): 4 failed, each a new
  assertion; 182 passed
green run (same files, the change): 186 passed
by hand or on a device: none; the plan names none
```

## Documentation

`mobile/doc/architecture/editor.md`, the two passages the plan names.
The `_leave` doc comment. No other doc describes the queue.

## Follow-up

None.

## Noticed

- V2's cost, as the plan wrote it: when back during a pick leaves a
  new note empty, the pick's sentence ("3 pictures are too large to
  attach.") shows only while the core answers three calls, then the
  discard replaces it.

Branch `fix/B128-say-empty-note-discarded-at-once`, tip `adbb5139`, cut
from main `7a590648`.
