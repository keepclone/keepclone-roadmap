# Log

## Baseline, at 7b8e129

`fvm flutter analyze`: no issues. `open_notes_view_test.dart` and
`trash_view_test.dart`: 66 passed.

## The nesting is right; no fix

B071 and F119 moved the code the description cites: the run's pause is
now `TrashActions.emptyTrash` (`trash_actions.dart`), the card's tap is
`NotesListScreen._tapped` through `_pushAndDrainOnReturn`, and
`TrashView` wires it with no busy check. `pausedDuring`'s `finally`
calls `resume()`, which drains only at zero, so the editor's resume
leaves the run's pause standing.

## Mutations

Each applied to `open_notes_view.dart`, run against both new tests, and
reverted.

- M1, `finally { _pauses = 0; await _drain(); }`: both red. Unit:
  `isPaused` expected true, was false. Widget: `ViewCount` since the run
  expected empty, was `[Command.viewCount(viewId: view-2)]`.
- M2, `await resume(); await _drain();`: both **green**. This is an
  equivalent mutant: `_drain`'s loop runs only while `_pauses == 0`, so
  a drain under a standing pause does nothing, and no test can tell it
  apart. The description's second mutation assumed `_drain` had no
  guard of its own.
- M2 with that loop guard also removed: both red. Unit: commands
  expected 3, were 5. Widget: the same stray `ViewCount`. So the tests
  catch a drain under the pause. The guard in `_drain` is what makes M2
  harmless, and removing it is what the tests catch.

## Gate

`fvm dart format .` changed 0 files; `fvm flutter analyze` found no
issues; `fvm flutter test` passed all 1072 tests.

## Tier

The worked repository's pre-commit hook refused the code commit while
the task sat in `backlog/` with status `in-progress`. `roady task
organize T065` moved it to the working set. The rename is staged in the
store and not committed there.
