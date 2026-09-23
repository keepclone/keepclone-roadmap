# Log

## Plan against 340f469

No drift. Every reference the plan makes still holds at 340f469:
`notes_list_screen.dart` build's `PopScope` at :691-704 (inside
:688-704), `_show` at :639-647, `trash_view_test.dart`'s loop at
:366-379, the "leaves the app, as the old client's did" sentence in
`notes-list.md`, and the Flutter 3.41.9 lines (`routes.dart:2037-2045`
and `:942-947`, `navigator.dart:5553-5561`, `drawer.dart:526-551`).

## Baseline, before any edit

```text
fvm flutter analyze   No issues found!
fvm flutter test      +1331: All tests passed!
```

## Red first

Against the screen at 340f469, six of the nine new tests fail, each
at the first check of Notes after the back that should have gone home:
the screen is gone, so the bar titled Notes is not found. Three pass,
as expected: back from Notes leaves the screen, back with the drawer
open on Notes closes it, and "twice from Archive leaves the screen" —
which the plan listed among the red ones, but one press already leaves
today, so the second is a no-op on the host. It is kept because it is
what fails when back never leaves (M3, M5 below).

The first run of the new file failed after the change too, for a
reason of the fake's: it answered `Settings` with `done`, the screen
drew no cards, and "in notes" was never found. The fake answers
`Settings` now, and the red run above is the one after that fix.

## Mutation table

Each mutation of the changed `notes_list_screen.dart`, run against
`notes_list_back_test.dart` (and M4 against
`notes_list_selection_test.dart`):

| # | Mutation | Caught by |
| --- | --- | --- |
| M0 | the screen at 340f469 (`canPop: !selecting`) | the six above |
| M1 | the drawer step never taken | drawer open on Archive |
| M2 | the selection step never taken | both selection tests |
| M3 | `canPop: false` | from Notes; twice from Archive |
| M4 | `canPop` ignores the selection | selection test: "the system back leaves the mode, not the screen" |
| M5 | the home step does nothing | seven of nine |

A first M1 (`if (false)`) did not compile under the test runner; it
was replaced by a condition that is always false at run time.

## Outside the plan, small

`trash_view_test.dart`'s `_pump` comment said the host is there "so
backing out has somewhere to go"; with the back tests gone, it now
says the host lets a test take the list off the navigator, which is
what `_removeTheList` still uses it for.

The status was not set to in-progress in `00-meta.yml`: this run was
told to write nothing to the store but the log and the result.

## Review

Branch `review/B095`: the executor's cc24aa6 rebased onto 46b3ce5
(no conflict), the review's changes squashed into it.

### Gate

```text
fvm dart format .     Formatted 204 files (0 changed)
fvm flutter analyze   No issues found!
fvm flutter test      +1339: All tests passed! (1338 + 1 review test)
greps                 10 testWidgets; the three "returns nothing" return nothing
cairn context notes_list_screen.dart
                      lists "A PopScope that cannot pop keeps the drawer open"
cairn arch check      10 notices, all core/ registries, none new
```

The first `dart format` in the fresh worktree also printed `Failed to
resolve package URI "package:flutter_lints/flutter.yaml"` (before the
first pub get); it changed nothing and did not recur.

### Mutations, re-run

Each against `notes_list_back_test.dart` and
`notes_list_selection_test.dart`, the screen restored after each:

| # | Mutation | Failed |
| --- | --- | --- |
| M0 | `canPop: !selecting` (the old screen) | the six home tests |
| M1 | drawer step never taken | drawer open on Archive |
| M2 | selection step never taken | both selection-on-destination tests, and "the system back leaves the mode, not the screen" |
| M3 | `canPop: false` | from Notes; twice from Archive |
| M4 | `canPop` ignores the selection | "the system back leaves the mode, not the screen" |
| M5 | home step does nothing | seven of nine |

All match the executor's table (M2 also trips the selection test on
Notes).

### Re-derived

- The trap holds against Flutter 3.41.9: `ModalRoute.popDisposition`
  (`routes.dart:2037-2045`) answers `doNotPop` for any pop entry that
  cannot pop before `LocalHistoryRoute`'s check (`:942-947`);
  `maybePop` (`navigator.dart:5553-5561`) then only invokes the handler.
  The drawer adds its entry on `AnimationStatus.forward`
  (`drawer.dart:543-551`).
- Predictive back: `PopScope.didUpdateWidget` sets `canPopNotifier`,
  which `ModalRoute` listens to and re-dispatches its
  `NavigationNotification`, so the preview follows the destination:
  no back-to-home preview on a label, Archive or Trash, nor on Notes
  while selecting or with the drawer open; the preview on Notes alone.
  The list is `home` of the root navigator (`main.dart` `_open`), so
  back from Notes closes the app.
- B073's go-home against a back press: both end in `_show(notes)`, and
  `_readLabels` evaluates `_kept(_showing)` after its await, so a back
  already taken leaves nothing to fight; whichever comes second is a
  no-op.
- The batch run (B057): back during a run clears the selection as
  before; a second back now goes to Notes instead of closing the app.
  That path (a destination change during a paused run) was already
  reachable through the drawer after the close control; B095 adds no
  new state to it.
- An editor over a destination: back is the editor route's, the list's
  scope is not consulted; the editor closes onto the destination.

### Changes

- `notes_list_back_test.dart`: "from the editor opened on Archive shows
  Archive" pins the last point (the fake now answers `Note`). It holds
  by construction of the navigator, so it was not seen red; it guards
  against a later back handler that is not route-scoped.
- `notes-list.md`: the destinations paragraph the change left
  ragged-wrapped is reflowed; no wording changed.
- No defect found in the screen.
