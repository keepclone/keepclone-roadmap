# Plan — F048

## Analysis

Three surfaces, sixteen controls, two style families in three shapes.

**The strip's background is `BottomAppBar`'s**, not the row's. `BottomAppBar`
paints a `PhysicalShape` at elevation 3 with a surface tint, wraps its child
in a `SafeArea`, and gives it a fixed 80dp height and 12/16 padding
(`material/bottom_app_bar.dart`). Removing it removes all five at once, so
the replacement has to put two of them back deliberately — the `SafeArea` and
a sensible height — and must not put the other three back.

**The `SafeArea` is `B014`'s, not decoration.** It is what keeps the strip
clear of the gesture inset when the keyboard is down, which is `B014`'s
second acceptance criterion. Losing it here would regress a task that just
landed. `SafeArea(top: false, ...)`: the strip's top edge is inside the
screen by definition.

**Leave the strip a background of its own to fill later.** `F056` gives both
bars a surface that appears while the note scrolls under them. It will want
one widget wrapping the row whose colour it can drive; this task should leave
the row wrapped in something — the `SafeArea`/`Padding` pair is enough — and
must not leave a `BottomAppBar` for `F056` to delete again.

**The controls, in full.**

| Where | Controls | States that occur |
| --- | --- | --- |
| `editor_bottom_bar.dart` | add, colour, formatting, undo, redo, more | enabled, disabled (add/colour when trashed; formatting when read-only or trashed; undo/redo by `canUndo`/`canRedo`). "More" is never disabled. |
| `markup_toolbar.dart` | H1, H2, Aa, bold, italic, underline | off and **on**; nothing here is ever disabled, since the row is only shown on a writable note |
| `markup_toolbar.dart` | clear formatting, close | one state, plus a flash on press |
| `note_editor_screen.dart:169-188` | pin, archive | enabled, disabled when read-only |

So disabled lives on the action row and in the app bar; selected lives only
among the six style toggles. Each state has a home where it can be tested.

**Two families, not one.** An action is filled always; a style toggle is
filled only while it is on. That is two `ButtonStyle`s, not one style in
three shapes — the difference is in `backgroundColor`'s resolution, not only
in `shape`.

**Three of these are not `Icon`s.** `_BlockStyleButton` renders `Text('H1')`
as its icon, and colours it by hand because an `IconButton` colours an `Icon`
through an `IconTheme` a `Text` never reads — the file already says so. Those
three labels must follow the same foregrounds as the icons beside them, or
the row will have three buttons in one colour and three in another. Today
they use `primary`/`onSurfaceVariant`; both change.

## Implementation Strategy

### 1. `core/theme/app_theme.dart`

Two private `ButtonStyle` builders resolving the two tables in
`10-description.md`, and three public `IconButtonThemeData` over them:

```dart
static IconButtonThemeData circularActions(ColorScheme colours) =>
    IconButtonThemeData(style: _actionStyle(colours, const CircleBorder()));

static IconButtonThemeData roundedActions(ColorScheme colours) =>
    IconButtonThemeData(style: _actionStyle(colours, _roundedControl));

static IconButtonThemeData formattingToggles(ColorScheme colours) =>
    IconButtonThemeData(style: _toggleStyle(colours, _roundedControl));
```

`_roundedControl` is the one `RoundedRectangleBorder` at radius 12, shared so
the app bar and an active toggle cannot drift apart.

`_actionStyle` sets `backgroundColor` and `foregroundColor` with
`WidgetStateProperty.resolveWith`, checking `WidgetState.disabled` first and
otherwise returning the enabled pair. `_toggleStyle` checks
`WidgetState.selected` and otherwise returns `Colors.transparent` over
`onSurface`. Both set `shape` from the argument and nothing else, so
Material's own sizing, ripple and state layers stay.

`IconButton` puts `WidgetState.selected` in the set when `isSelected` is true
(`material/icon_button.dart`), so the toggles get the selected row for free
and `isSelected` keeps working exactly as it does today.

Document *why* these are builders taking a `ColorScheme` rather than entries
on `ThemeData`: a global `iconButtonTheme` would fill every icon button in
the app.

### 2. `editor_bottom_bar.dart`

`BottomAppBar` becomes:

```dart
SafeArea(
  top: false,
  child: Padding(
    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 8),
    child: IconButtonTheme(
      data: AppTheme.circularActions(Theme.of(context).colorScheme),
      child: Row(...),   // unchanged
    ),
  ),
)
```

The horizontal padding is 8 rather than `BottomAppBar`'s 16 because each
button now carries its own inset; aim for the first circle's left edge to sit
near the body's 16 (`note_editor_screen.dart:191`) and adjust by eye. Do not
re-impose an 80dp height — the strip is as tall as its buttons, and every dp
it gives up is a line of note.

### 3. `markup_toolbar.dart`

The same `SafeArea`/`Padding` wrapper in place of `BottomAppBar`, so the two
rows still swap into an identically shaped strip, and
`AppTheme.formattingToggles` over the whole row.

Then two changes inside it:

**`_BlockStyleButton`'s `Text`** becomes `active ? colours.onSecondaryContainer
: colours.onSurface`, matching the icons. Keep the comment explaining why the
colour is stated at all, and update it to name the new roles.

**Clear formatting and close** get a private `_FlashOnPress` — a small
`StatefulWidget` that renders the `IconButton` itself, so the two call sites
stay one widget each:

```dart
class _FlashOnPress extends StatefulWidget {
  const _FlashOnPress({
    required this.tooltip,
    required this.icon,
    required this.onPressed,
  });
```

Its state owns an `AnimationController` of 280ms driving a
`TweenSequence<double>` of `ConstantTween`s with weights 80, 60, 80, 60 over
values 1, 0, 1, 0 — on, off, on, off, ending bare. `onPressed` calls
`widget.onPressed()` first and `controller.forward(from: 0)` second, so the
action never waits on the animation and a second press restarts the flash
rather than queueing one.

The fill is delivered the same way every other fill on this screen is: an
`AnimatedBuilder` wraps the button in an `IconButtonTheme` carrying
`AppTheme.formattingToggles` when the sequence reads 0 and a *selected*
variant of it when it reads 1. Simplest form of that variant: pass the
resolved background straight through `IconButton.style`, as
`ButtonStyle(backgroundColor: WidgetStatePropertyAll(...))` merged over the
theme, so the shape and every other property still come from one place. Take
whichever of the two reads more plainly; do not build a second style family
for it.

### 4. `note_editor_screen.dart`

The `AppBar`'s `actions:` becomes a single child wrapping both buttons, so
there is one theme node rather than two:

```dart
actions: [
  IconButtonTheme(
    data: AppTheme.roundedActions(Theme.of(context).colorScheme),
    child: Row(mainAxisSize: MainAxisSize.min, children: [ ...the two ]),
  ),
],
```

`IconButtonTheme` beats the `IconTheme` an `AppBar` installs
(`icon_button.dart:1015`), and the explicit `foregroundColor` survives the
merge. Neither button gets `isSelected`: pin and archive carry their state in
their glyph, and giving them the selected state would fill them with the
accent (`10-description.md`, "Pin and archive keep a neutral fill").

## Files to Modify

| File | Region |
| --- | --- |
| `frontend/lib/core/theme/app_theme.dart` | three builders over two private styles and one shared shape |
| `frontend/lib/notes/presentation/note_editor/widgets/editor_bottom_bar.dart` | `EditorBottomBar.build` only; the six button classes are untouched |
| `frontend/lib/notes/presentation/note_editor/widgets/markup_toolbar.dart` | `MarkupToolbar.build`, `_MarkupButtons.build`, `_BlockStyleButton.build`, and a new private `_FlashOnPress` |
| `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart` | the `AppBar.actions` list, ~169-188, and nothing else |
| `frontend/doc/architecture/editor-screen.md` | the bottom-bar section: the strip has no surface, the controls do — and in the markup-row section, that a fill there means "on" |
| `frontend/test/notes/editor_bottom_bar_test.dart`, `markup_toolbar_test.dart`, `note_editor_screen_test.dart`, and one new theme test | see below |

**Collision note.** `B014` owns `_bottomStrip` and the
`bottomNavigationBar:` argument; `F047` and `B013` own `initState`, the
`body:` argument and `_TapNotice`. This task touches only `AppBar.actions`
in that file. `B012` will later add `Semantics` around these same controls —
keep every `tooltip` so it has something to attach to. `F056` comes after
this task and wraps what this task leaves; do not build any of it here.

## Tests

`testWithHarness` and `package:checks` throughout.

1. **`frontend/test/core/control_chrome_contrast_test.dart`** (new, a plain
   VM-style `flutter_test` file, no widgets) — for `AppTheme.light()` and
   `AppTheme.dark()`, compute the WCAG ratio from `Color.computeLuminance()`
   for each pair in both tables and `check(ratio).isGreaterOrEqual(4.5)`.
   Include the unfilled pair, `onSurface` on `surface`, since that is what an
   off toggle actually renders as. This is what turns the accessibility
   criterion into a fact rather than an opinion, and it is what would have
   caught `outline`. If a pair fails, stop and report it — do not quietly
   substitute a role.
2. **`editor_bottom_bar_test.dart`** — `the strip paints no surface of its
   own`: `check(find.byType(BottomAppBar).evaluate()).isEmpty()`. And `a
   disabled control is filled differently from a live one`: mount the bar
   with `readOnly: true` (formatting disabled, more enabled), read the
   resolved `backgroundColor` off each `IconButton`'s effective style, and
   check the two differ.
3. **`markup_toolbar_test.dart`** — three behaviours:
   - `a style that is off carries no fill`: the resolved background is
     transparent.
   - `a style that is on is filled`: toggle bold, then compare against the
     same button before the toggle. The existing `reportsActive` helper reads
     `isSelected` and is unaffected.
   - `closing acknowledges the press twice`: tap close, then pump in steps
     across the 280ms and check the fill goes filled, bare, filled, bare. Its
     partner: `the press is not delayed by the flash` — `onClose` has already
     fired at `pump(Duration.zero)`.
4. **`note_editor_screen_test.dart`** — `the app bar's actions are rounded,
   not round`: the shape resolved for pin/archive is a
   `RoundedRectangleBorder`, and the action row's is a `CircleBorder`. One
   test, both shapes, because the point is the contrast between them. And
   `pinning does not change the button's fill`: the resolved background is
   the same before and after `togglePinned`.

Read a button's effective style through
`tester.widget<IconButton>(...).style` merged with
`IconButtonTheme.of(element)`; if that reads awkwardly, assert on the
rendered `Material`'s `shape` and `color` under each button instead —
whichever states the behaviour more plainly. Whichever is chosen, use it in
all four files rather than one per file.

**Only the eye can settle** whether the circles read as controls against the
note in each brightness, whether the bare formatting row still reads as a row
of controls, and whether two flashes at 80ms land as an acknowledgement
rather than a glitch. Run the app in light and dark (`fvm flutter run`,
switch the device theme) and say in `50-result.md` what you saw. The contrast
numbers are the test's job, not the eye's.

## Task Checklist

1. `app_theme.dart` builders, then the contrast test — get the numbers green
   before any widget changes.
2. `editor_bottom_bar.dart`, with the `SafeArea` back in place.
3. `markup_toolbar.dart`: the wrapper, the three `Text` labels, then
   `_FlashOnPress`.
4. `note_editor_screen.dart`'s two actions.
5. Widget tests 2-4.
6. `cd frontend && fvm flutter test && fvm flutter analyze && fvm dart format .`
7. Look at it, both brightnesses, keyboard up and down, and press close a few
   times.
8. Update `frontend/doc/architecture/editor-screen.md`.
9. `50-result.md`, commit proposal
   `style(editor): put the chrome on the controls, not on the bar`.

## Risks

- **Regressing `B014`.** Deleting `BottomAppBar` deletes its `SafeArea`.
  Mitigated by putting it back explicitly and by `B014`'s own keyboard tests,
  which must still pass afterwards.
- **A global theme by accident.** If `IconButtonThemeData` ends up on
  `ThemeData`, every icon button in the app grows a filled background. The
  builders take a `ColorScheme` and return the data precisely so there is
  nothing to register.
- **The formatting row losing its edges.** With six of eight controls bare
  against a bare strip, the row is far quieter than the one it replaces —
  which is the point, but it is also the thing most likely to come back at
  review. Check it against a long note in both brightnesses before calling it
  done, and say in `50-result.md` what it looked like.
- **The flash reading as a rendering fault.** Two hard on/off steps in 280ms
  is deliberately abrupt; if it reads as a glitch rather than an answer,
  report that with the timing tried rather than silently softening it into a
  fade — the shape of the feedback was decided with the user.
- **The `Text` labels drifting from the icons.** Only caught by eye or by a
  test that reads their colour; the plan colours them in the same step.
- **The row overflowing.** The action row's six controls at 48dp fit a phone;
  the markup row already scrolls horizontally and keeps its close button
  fixed. Neither changes, but circles make the action row look fuller — check
  the narrowest layout the app claims to support (`frontend/CLAUDE.md`,
  Layout).
