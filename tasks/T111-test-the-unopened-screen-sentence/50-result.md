# Result: T111

Branch `test/T111-list-says-a-screen-could-not-open`, tip `dc816532`,
one commit on b7895fdc.

## Commit

Committed on the task branch by this executor, with the lead's
permission:

```text
test(notes): show what the list says when a screen over it cannot open

Nothing checked the sentence _runCovered says when a push over the
list throws, nor that the view stays live and the throw is logged
once with its stack trace. The tests host the list under a navigator
whose push throws, since a screen whose build throws never makes its
push throw; the notes-list page now says so.

Closes T111
```

Steps the lead took over: `roady task start` and `roady task review`
(no roady status command was run here), and the commit.

## Summary

Three widget tests in `notes_list_selection_test.dart`, group
`the destinations`, host the list under `_RefusingNavigator`, a
`Navigator` whose state's `push` throws a known `StateError`. A card's
tap then goes through `_pushAndDrainOnReturn` → `_runCovered` →
`pausedDuring`, the real path. Nothing under `mobile/lib/` changed.
All three claims held on the unchanged tree: the list says the right
thing. One trap (veto row 5) went into `notes-list.md` after the fact
was seen to hold.

## Acceptance Criteria

```yaml
sentence in one snack bar, nothing else said:
  test: "a card whose screen cannot be opened says so in one snack bar,
    and says nothing else"
  checks: one SnackBar; every Text inside snack bars equals
    ['That screen could not be opened. Try again.'] (an action's
    label would show here); no NoteEditorScreen
  mutation 1: _runCovered's _say removed
    -> red: 'Found 0 widgets with type "SnackBar"'
  mutation 2: same sentence with a SnackBarAction 'Retry'
    -> red: "Actual: ['That screen could not be opened. Try again.',
       'Retry'] Which: has more elements than expected"
list still draws a change made elsewhere:
  test: "a card whose screen cannot be opened leaves the view live"
  mutation 3: pausedDuring's resume moved from the finally into the try
    -> red: 'Found 1 widget with type "NoteCard"', 2 expected
one SEVERE record with the throw and its stack trace, no note text:
  test: "a card whose screen cannot be opened logs what was thrown,
    once, with no note text"
  checks: _severe(records).single; level SEVERE; error identical to
    the navigator's StateError; stackTrace not null; message lacks
    the card's text 'groceries'
  mutation 4: stack trace dropped from _logger.severe
    -> red: 'Expected: a StackTrace? ... Actual: <null>'
  mutation 5: the log line removed -> red: 'Bad state: No element'
  mutation 6: the log line written twice
    -> red: 'Bad state: Too many elements'
  not mutated: "no note text" — pausedDuring holds no note text to
    leak, so a mutation would be invented; the check mirrors T062's
held by widget tests in mobile/test/notes/list/ that fail when what
they guard is taken out: mutations 1-6 above, each reverted;
  `git status` clean at the tip, `git diff b7895fdc --stat` names
  only the test file and notes-list.md
format, analyze, test clean: see Tests
```

Mutations 3-6 also turn T062's account and settings tests red, since
they share `pausedDuring`; mutations 1 and 2 touch `_runCovered` and
turn only the new test red.

## Changes

```yaml
mobile/test/notes/list/notes_list_selection_test.dart:
  _refused, _couldNotOpen, _RefusingNavigator(+State),
  _pumpUnderARefusingNavigator (beside _pumpOver, which is unchanged),
  _snackBarTexts, and the three tests after T062's four
mobile/doc/architecture/notes-list.md:
  trap "A screen whose build throws does not make its push throw",
  binding notes_list_screen.dart, under "The list pauses while another
  route is on top"
```

## Tests

```yaml
fvm dart format .:      "Formatted 267 files (0 changed)"
fvm flutter analyze:    "No issues found!"
cairn arch check:       "no findings"
fvm flutter test:       "+2390: All tests passed!" at the tip
selection test file:    67 at b7895fdc, 70 at the tip, all passing
new tests on unchanged lib/: green (claims hold; no finding)
row 5 fact: scratch widget test outside the tree, a MaterialPageRoute
  whose builder throws: "thrown by push: null", "reported from the
  build: Bad state: the build threw", "push future rejected with: null;
  answered: false"
cairn context notes_list_screen.dart: lists the new trap
```

The base full-suite run raced the edit and also counted 2390, so it is
no base count; the file-level 67 → 70 is (40-log.md).

## Documentation

The trap of veto row 5, nothing else in `notes-list.md`. The page's
pause section already says a route that throws is said and logged.

## Follow-up

None filed.

Noticed: the `+` path's empty note when its push fails (plan Risks)
was not exercised; the tests tap a card only.

Tip after the rebase onto f435e901: 7d7281fb (the same change; suites rerun green by the lead).
