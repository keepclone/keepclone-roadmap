# Execution Log — F048

## 2026-08-15 — start

Branch `style/F048-editor-control-chrome`, cut from local `main`
(`5c1b80b`). `B014` is `done`, so the dependency holds and the strip
already rides the keyboard.

Read before touching anything: `10-description.md`, `20-prompt.md`,
`30-plan.md`, `frontend/CLAUDE.md`, the four source files, the three test
files, and `frontend/doc/architecture/editor-screen.md` (the bottom-bar and
markup sections).

### What the Flutter SDK actually does, checked rather than assumed

Everything below is from the pinned SDK (`~/fvm/versions/3.32.0`,
`.fvmrc` pins 3.32.0), because the plan rests on four claims about it:

- `IconButton.themeStyleOf` returns
  `IconButtonTheme.of(context).style?.merge(iconThemeStyle)`
  (`material/icon_button.dart:1015`). `a.merge(b)` keeps `a`'s non-null
  values, so an `IconButtonTheme` does beat the `IconTheme` an `AppBar`
  installs. The plan's claim holds.
- `_IconButtonDefaultsM3` colours the icon through `foregroundColor`, not
  `iconColor` — there is no `iconColor` override in that file at all — so
  `foregroundColor` is the property to set.
- `_SelectableIconButton` puts `WidgetState.selected` in the controller's
  set exactly when `isSelected` is true (`icon_button.dart:886`), so the
  six style toggles reach the "on" row of the table for free.
- `ButtonStyleButton.build` renders `Material(color: resolvedBackgroundColor,
  shape: resolvedShape.copyWith(side: resolvedSide), ...)`
  (`button_style_button.dart:594`). That `Material` is what actually paints
  the chrome, which settles the open question in the plan's Tests section:
  the tests read the rendered `Material` under a button rather than
  re-resolving a `ButtonStyle` by hand, because that is the thing on screen.

Also confirmed from the same defaults: container 40x40 (`minimumSize`),
`padding` 8, `iconSize` 24, and no default `textStyle` — which is why
`_BlockStyleButton`'s `Text` has to state its own colour, as the comment
already in that file says.

## 2026-08-15 — deviations from the plan, and why

### Four theme builders, not three

`30-plan.md` names three (`circularActions`, `roundedActions`,
`formattingToggles`). The flash needs a fourth, `litFormattingToggle`,
because the plan left its delivery open ("take whichever of the two reads
more plainly") and both of its suggestions put `secondaryContainer` in the
widget. A fourth builder over the *same* private `_toggleStyle` keeps the
prompt's harder rule — no colour outside `app_theme.dart` — and costs one
three-line method. The two are the same style with `on` forced, so the lit
flash and a live toggle cannot drift apart.

### The flash does not use `isSelected`

The obvious cheap flash is `isSelected: _lit` on the two buttons, which
would reach the "on" row through the theme already there. Rejected:
`IconButton` reports `isSelected` to the semantics tree, so clear-formatting
and close would announce themselves as *selected* for 80ms of every press.
`B012` is about to build on these semantics. An `IconButtonTheme` swap
around the button changes the paint and says nothing to a screen reader.

### The controller rests at 1, not at 0

A `TweenSequence` evaluates to its *first* value at `t == 0`, so a
controller resting at 0 would leave both buttons permanently filled — the
exact opposite of the criterion. The controller is therefore constructed
with `value: 1`, where the sequence ends bare, and each press runs
`forward(from: 0)`. Same restart-on-repress behaviour the plan asked for.

### `markup_toolbar_test.dart` keeps `testWidgets`, not `testWithHarness`

`20-prompt.md` asks for `testWithHarness` throughout. That file opens with a
comment saying it deliberately has no harness — the row takes an
`EditorState` and nothing else, so it is drivable with no note, no database
and no sync module. Matching the file it is added to beats matching the
prompt here; the new cases follow its existing `MaterialApp` +
`AppTheme.light()` shape. The other three files do use the harness, as they
already did.

## 2026-08-15 — two things the SDK settled that the plan left open

**The flash needs no `animationDuration` override.** The obvious worry was
that `Material` lerps its colour over `ButtonStyle.animationDuration`
(200ms by default), which would smooth two 80ms steps into one faint pulse.
It does not: `_MaterialInterior` tweens elevation, shadow, surface tint and
shape, but reads `widget.color` straight
(`material/material.dart`, `_MaterialInteriorState.build`). So the steps
land hard with nothing asked for. Recorded in the code and in
`editor-screen.md`, because the next person to look at a flash that seems
soft will reach for exactly the knob that is not the problem.

**The horizontal padding is 12, not the plan's 8.** Measured rather than
guessed: an icon button's container is 40dp inside a 48dp tap target, so the
circle's left edge sits 4dp inside the padding. 12 puts it at 16, which is
the body's own inset (`note_editor_screen.dart`). The strip comes out 64dp
tall against `BottomAppBar`'s fixed 80.

## 2026-08-15 — a trap in testing the flash

The first pump after `AnimationController.forward` reports **zero** elapsed
however much clock time it is given: a `Ticker` takes its start time from
the first frame it sees. A test that samples straight at 100ms therefore
reads the value at 0 and sees the flash still lit. The first sample of a
sequence has to be `pump(Duration.zero)`. Cost one red test; written into
the helper's doc comment.

## 2026-08-15 — checked, and what could not be

`fvm flutter test` 861 passing, `fvm flutter analyze` clean,
`fvm dart format .` applied.

The eye check did not run on a device. The Android emulator on this machine
is shared with the sibling checkouts and installing over it would have
disturbed whatever they are running; the Linux desktop target would have
opened windows on the user's own screen. Instead both real rows and an app
bar carrying the same builder were rendered offscreen at 2x in both
brightnesses through `RenderRepaintBoundary.toImage`, and the flash was
sampled inside all four of its spans. Shapes, fills and geometry are exact
there; text and icons are the test font's boxes, and a real device, the
note scrolling under the strip and the flash at true speed are not covered.
`50-result.md` says which is which and does not blur them.

Status → `review`.
