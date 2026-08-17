# Execution Prompt — B014

Lift the note editor's bottom strip clear of the soft keyboard.

Read `10-description.md` first — its **Cause** section is the diagnosis, do
not redo it. Then `30-plan.md`.

## What to do

In `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart`,
pad the widget handed to `Scaffold.bottomNavigationBar` by
`MediaQuery.viewInsetsOf(context).bottom`. That single padding does both
halves of the fix, because the Scaffold measures the padded widget: the strip
lands on top of the keyboard, and `bottomWidgetsHeight` grows by the same
amount, so the body stops above the strip instead of behind it.

Do **not**:

- change `resizeToAvoidBottomInset` (its default, `true`, is what makes the
  body give way at all);
- touch `AndroidManifest.xml` — `adjustResize` is already set and is not the
  cause;
- add a `SafeArea` of your own. `BottomAppBar` already has one, and a second
  would double the gesture inset with the keyboard down;
- restructure the screen into a `Column`, or move the strip into `body`.
  Everything else on this screen assumes the `Scaffold` slots.

## Scope

One file in `lib/`, one file in `test/`. Both rows — `EditorBottomBar` and
`MarkupToolbar` — are fixed by the same wrapper because `_bottomStrip`
returns either one; neither widget file changes.

`F048` will later strip the `BottomAppBar` out of both rows. Keep the fix in
`note_editor_screen.dart`, not inside the rows, so nothing here is deleted
by that task.

Other agents are editing this same file: `F047` and `B013` work on the
editor body and its focus. Stay inside `_bottomStrip` and the
`bottomNavigationBar:` argument.

## Definition of done

- The acceptance criteria in `10-description.md`.
- New widget tests in `frontend/test/notes/note_editor_screen_test.dart`,
  written with `testWithHarness` and `package:checks`, named after the
  behaviour.
- `fvm flutter analyze` clean, `fvm flutter test` green, `fvm dart format .`
  applied.
- Say in `50-result.md` which part was verified only by hand on a device.
