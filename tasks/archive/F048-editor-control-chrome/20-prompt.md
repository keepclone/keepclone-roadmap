# Execution Prompt — F048

Give the note editor's icon controls their own chrome, and take the bar's
away.

Read `10-description.md` first — its **Decision** section settles the roles,
the radius, the flash and how the shapes are applied. Do not re-open those.
Then `30-plan.md`.

`B014` must be done first: it is what puts the strip above the keyboard, and
this task removes the `BottomAppBar` that currently supplies the strip's
`SafeArea`. Re-adding that `SafeArea` is part of this task, not an optional
tidy — without it `B014`'s "clear of the gesture inset" criterion regresses
the moment the `BottomAppBar` goes.

`F056` comes after this one and gives both bars a surface that appears while
the note scrolls under them. Nothing of that belongs here. What this task
owes it is a strip whose background is some widget's business rather than
`BottomAppBar`'s, so `F056` is an addition and not an undo.

## What to do

1. `app_theme.dart` — three `IconButtonThemeData` builders over two shared
   private `ButtonStyle`s and one shared radius-12 shape: circular actions
   for the bottom row, rounded actions for the app bar, rounded toggles for
   the formatting row. Colours resolved with
   `WidgetStateProperty.resolveWith` over the two tables in **Decision**.
2. `editor_bottom_bar.dart` — drop `BottomAppBar`; the row paints nothing.
   Wrap the row in `IconButtonTheme` with the circular actions.
3. `markup_toolbar.dart` — the same wrapper, the toggle theme over the row,
   and re-colour `_BlockStyleButton`'s `Text` label to match the new
   foregrounds (an `IconButton` colours an `Icon` through an `IconTheme` a
   `Text` never reads — the comment already in that file says so). Then
   clear-formatting and close get the two-flash acknowledgement.
4. `note_editor_screen.dart` — wrap the app bar's two actions in one
   `IconButtonTheme` with the rounded actions.

## Do not

- Change what any control *does*, or which controls exist. Enabled/disabled
  logic, the `showHistory` rule, the sheets — all untouched. The flash is
  feedback beside `onPressed`, never in front of it.
- Give pin or archive an `isSelected`. Their state is in the glyph, and a
  selected fill would put the app's accent in the app bar.
- Remove or reword a `tooltip`. `B012` is going to hang `Semantics` labels
  off these controls; leave it something to build on.
- Put an `IconButtonTheme` on `ThemeData`. It would reach every screen.
- Introduce a hardcoded `Color`, or a colour outside `app_theme.dart`.
- Soften the flash into a fade, or drop it to one blink, because it looks
  odd. Report what it looked like instead — its shape was decided with the
  user.
- Touch `_bottomStrip`, the `bottomNavigationBar:` argument, the `body:`
  argument or `initState` in `note_editor_screen.dart` — `B014`, `F047` and
  `B013` are in those regions.

## Definition of done

- The acceptance criteria in `10-description.md`.
- Widget tests as listed in `30-plan.md`, with `testWithHarness` and
  `package:checks`.
- `fvm flutter analyze` clean, `fvm flutter test` green, `fvm dart format .`
  applied.
- `50-result.md` says what was checked by eye in each brightness — including
  how the quieter formatting row and the flash actually read — and what a
  test proved, and does not blur the two.
