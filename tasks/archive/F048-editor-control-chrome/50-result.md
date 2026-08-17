# Result — F048

## Commit

```text
style(editor): put the chrome on the controls, not on the bar

Both rows of the editor's bottom strip were a BottomAppBar, so a filled
surface ran the width of the screen under plain icon buttons — and once
B014 floated the strip above the keyboard, that surface became a band of
colour between the note and the keyboard with the controls reading as part
of it. The app bar had the opposite problem: pin and archive were bare
glyphs with nothing marking their hit area.

The strip now paints nothing and each control carries its own background:
a circle on the action row, a rounded rectangle in the app bar, and in the
formatting row a rounded rectangle only while a style is on. Clear
formatting and close have no on-state, so they answer a press by flashing
that same fill twice and going bare again.

Closes F048.
```

## Summary

Sixteen controls across three surfaces, two style families in three shapes,
decided in `app_theme.dart` and applied through scoped `IconButtonTheme`s.

The action row and the app bar share one family — filled whenever they are
on screen, in neutral surface-container roles, because the seed of this app
is amber and the accent on eight buttons that mean nothing in particular
would leave the style toggles no colour to say "on" with. The formatting row
is the other family: bare while off, `secondaryContainer` while on. The two
are told apart by where they are, which is the same way the circles and the
rounded rectangles are.

Nothing any control *does* changed. No `onPressed`, no enabled/disabled
rule, no `showHistory`, no sheet, and every `tooltip` is still there for
`B012` to hang a `Semantics` label off.

## Changes

| File | What |
| --- | --- |
| `frontend/lib/core/theme/app_theme.dart` | four `IconButtonThemeData` builders over two private `ButtonStyle`s and one shared radius-12 shape |
| `.../note_editor/widgets/editor_bottom_bar.dart` | `BottomAppBar` → `SafeArea`/`Padding`/`IconButtonTheme`; the six button classes untouched |
| `.../note_editor/widgets/markup_toolbar.dart` | the same wrapper with the toggle chrome, `_BlockStyleButton`'s label re-coloured, and a new private `_FlashOnPress` |
| `.../note_editor/note_editor_screen.dart` | `AppBar.actions` becomes one `_PinAndArchive` widget; nothing else in the file |
| `frontend/doc/architecture/editor-screen.md` | the bottom-bar and markup-row sections |
| `frontend/test/core/control_chrome_contrast_test.dart` | new |
| three existing widget test files | eleven new cases |

Four departures from `30-plan.md`, each argued in `40-log.md`: a fourth
theme builder for the flash (so no colour is decided outside
`app_theme.dart`); the flash driven by an `IconButtonTheme` swap rather than
`isSelected` (which would announce "selected" to a screen reader for 80ms
of every press); the flash's controller resting at `value: 1` (a
`TweenSequence` reads its *first* value at 0, so resting there would leave
both buttons permanently filled); and `markup_toolbar_test.dart` keeping the
`testWidgets` shape its own header argues for instead of `testWithHarness`.

Horizontal padding is 12, not the plan's 8: an icon button's 40dp container
sits inside a 48dp tap target, so 12 puts the first circle's left edge at
exactly 16 — the body's own inset. Measured, not guessed. The strip is 64dp
tall where `BottomAppBar` fixed it at 80.

## Tests

`fvm flutter test` — **861 passing, none skipped, none failing**. `fvm
flutter analyze` clean. `fvm dart format .` applied.

What a test proves:

- **`control_chrome_contrast_test.dart`** computes the WCAG ratio for every
  pair in both tables, in both schemes. All eight clear 4.5:1; the worst is
  **7.25:1** (a style toggle that is on, in dark). For the record, the
  numbers are light 13.27 / 8.43 / 13.28 / 16.30 and dark 9.56 / 10.07 /
  7.25 / 14.33 for enabled action, disabled action, toggle on, toggle off.
  The same file measures the role the description rejected: `outline` on
  `surfaceContainerLow` is **4.05:1** in light, so the rejection was right
  and would not have been visible any other way.
- **`editor_bottom_bar_test.dart`** — no `BottomAppBar` survives; the strip
  holds exactly six controls and exactly six `Material`s, so nothing paints
  behind them; all six are `CircleBorder` on `surfaceContainerHighest`; a
  disabled one is on `surfaceContainerLow` while a live one beside it is
  not; and the row still clears a 24dp gesture inset, which is the `B014`
  criterion that the deleted `BottomAppBar` used to supply.
- **`markup_toolbar_test.dart`** — the strip paints nothing behind its eight
  controls; an off toggle is transparent; a live one is
  `secondaryContainer` in a `RoundedRectangleBorder` while its neighbour
  stays bare; the `H1` label and the bold icon carry the *same* colour both
  off and on; closing goes filled → bare → filled → bare and ends bare, sampled
  inside all four spans;
  `onClose` has already fired at `pump(Duration.zero)`; and a second press
  restarts the sequence rather than queueing one.
- **`note_editor_screen_test.dart`** — pin and archive resolve to
  `RoundedRectangleBorder` while the action row's "more" resolves to
  `CircleBorder`, in one test because the point is the contrast; and pinning
  the note leaves the button's fill exactly as it was.

All four files read the rendered `Material` under a control rather than
re-resolving a `ButtonStyle` by hand. That is the widget
`ButtonStyleButton.build` puts the fill and the shape on, so a test cannot
agree with a theme that never reached the screen.

## What was checked by eye

Not on a device. The Android emulator on this machine was shared with the
other agents' checkouts at the time and installing over it would have
disturbed whatever they were running, and the Linux desktop target would
have opened windows on the user's own screen — so the two real rows and an
app bar carrying the same builder were rendered offscreen at 2x in both
brightnesses and the pixels were read instead. **What that cannot show is a
real device, the note scrolling under the strip, and the flash in motion at
true speed; text and icons render as the test font's boxes.** Shapes, fills
and geometry are exact. With that stated, what the renders show:

- **The circles read as controls in both brightnesses.** In light they are a
  clear warm step above the note; in dark they are quieter but unmistakably
  present, never washing into the background. The strip has no edge of its
  own — the note's surface runs straight through it.
- **Disabled reads as disabled.** The greyed redo circle is visibly flatter
  than the five beside it in both brightnesses, and the difference is
  carried by the fill before the icon is even looked at, which is what the
  decision was betting on. In dark the gap is smaller than in light but
  still plain.
- **The app-bar buttons are unmistakably rounded rectangles**, not
  squircles and not circles; radius 12 on a 40dp container reads as a
  distinctly different shape from the row below at a glance.
- **The formatting row is much quieter than the one it replaced**, which is
  the risk `30-plan.md` names. It holds up: with two styles on, the amber
  toggles are the only filled things in the row and the bare six sit evenly
  spaced beside them, so it still reads as a row of controls rather than as
  loose glyphs. This is the thing most worth a second opinion at review.
- **The flash is a definite blink, not a shimmer**, in both brightnesses —
  the fill is at full strength within the first frame, gone completely in
  the second sample, and back at full strength in the third. Frames were
  sampled inside all four spans. In light it is a soft amber wash over a
  near-white surface; in dark it is a much stronger jump. It is legible in
  both, but light is the weaker of the two, and if it is judged too quiet
  that is a colour question, not a timing one. Nothing was softened: the
  timings are the 80/60 that were decided.
- **Material's ripple survives the flash** and is visible in the samples
  after the sequence ends, as its own faint state layer. The two do not
  fight.

## Follow-up

- **Nothing here is `F056`'s.** The strip's background is now the
  `SafeArea`/`Padding` pair's business rather than `BottomAppBar`'s, so the
  scroll-aware surface is an addition to that wrapper and not an undo.
- **`B012` has what it needs.** Every `tooltip` on all sixteen controls
  survived, and `_FlashOnPress` deliberately avoids `isSelected` so the two
  controls that flash do not announce a selection they do not have.
- **The light-mode flash is the one thing to look at on a real screen**
  before this is called settled, per the note above.
