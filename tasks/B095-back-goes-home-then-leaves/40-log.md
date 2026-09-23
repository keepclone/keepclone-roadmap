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
