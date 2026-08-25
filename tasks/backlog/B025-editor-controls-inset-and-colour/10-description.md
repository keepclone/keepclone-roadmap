# Line the editor's controls up with the note, and colour them with it

# Abstract

The app bar's actions run to the screen edge instead of the note's ruler,
and every control the editor shows stays grey on a coloured note.

# Context

Two defects on the same chrome, found together on the shipped app and kept
together because the fix touches one file at each end.

**The right edge.** The note's body is inset by
`EdgeInsets.symmetric(horizontal: 16)` and the bottom strip pays the same
16 by a different route — `horizontal: 12` plus the 4 an M3 `IconButton`
leaves between its 48dp box and its 40dp fill. The app bar pays nothing:
`AppBar.actionsPadding` defaults to `EdgeInsets.zero` in Flutter 3.32.0, so
the trailing action's box ends on the screen edge and its fill 4dp short of
it. The three rulers on one screen therefore read 16, 16 and 4, and the
archive button looks pushed off the side.

**The colour.** `F014` gave a note a colour and `ADR-0033` says the whole
screen wears it: the `Scaffold`, the app bar at rest, the strip's surface
and a lifted line all resolve from `NotePalette`. The controls did not come
with them. `AppTheme._actionStyle` fills with
`colours.surfaceContainerHighest` and `AppTheme._toggleStyle` with
`colours.secondaryContainer`, both read
straight off the scheme, so on a green note the pin, the archive, the
checkbox menu, the add, the colour, the formatting, the undo, the redo and
the overflow are nine grey pills on green — and an amber
`secondaryContainer` behind a lit style toggle is a second unrelated colour
on top of that. Keep tints all of
them: the screenshots show a green note with green pills and a dark red one
with red pills, in both brightnesses.

`NotePalette.barSurfaceOf` already says how a surface over a note is
derived — the note's colour with `onSurface` blended in at 7% — and its doc
comment says why the alpha is a ceiling and not a taste: the controls on
that bar are `onSurface` over it, and 0.07 is the largest step that keeps
every one of the eleven swatches clear of 4.5:1 in dark. A control's fill
sits one rung *above* the bar in the same ladder, so it needs its own step
and its own measurement rather than a second call to that one.

`_actionStyle`'s doc comment already argues the disabled case from this:
"these controls sit on a strip that paints `barSurface` while the note runs
under it and `surface` otherwise, so any fixed near-surface fill is the
wrong one half the time". That reasoning is right and its conclusion is
incomplete — it is equally wrong on a coloured note, and today's fill is
the fixed one it warns about.

# Goal

**One ruler down the right of the editor, and one colour across everything
on it.**

The app bar's actions end where the note's text ends: the trailing control's
*fill* lands on the same 16 the body and the strip already use, which is
`actionsPadding` of 12 given the 4 the button leaves inside its own box.

Every control the editor draws resolves its fill from the note's colour when
it has one and from the scheme when it does not — the app bar's rounded
actions, the strip's circular ones, and the formatting row's toggles in both
states. The ladder stays in order and stays legible: note, bar over it,
control on that bar, with the icon on the control clearing 4.5:1 against it
for all eleven swatches in both brightnesses, the way
`control_chrome_contrast_test.dart` already holds the uncoloured pairs.

A note with no colour looks exactly as it does today.

# Open Questions

```yaml
control_step:
  question: how far above barSurfaceOf a control's fill sits
  why_open: it is a measurement, not a preference - the same 4.5:1 ceiling
    that fixed barSurfaceOf's 0.07 decides it, over eleven swatches and two
    brightnesses
lit_toggle:
  question: what a style toggle wears when it is on, on a coloured note
  why_open: secondaryContainer is the app's accent and says "on"; a tint of
    the note is the note's colour and says "here". Keep's own screenshots do
    not show a lit toggle, so this has no reference answer
disabled:
  question: whether a disabled control still paints nothing on a coloured
    note
  why_open: today it drops its fill so it stops looking pressable, which
    reads against surface; against a note colour the same absence may read
    as a hole
```

# Acceptance Criteria

```yaml
- given: any note in the editor
  when:  the app bar is drawn
  then:  the trailing action's fill ends on the same vertical line the
         note's text and the bottom strip's last control end on

- given: a note with one of the eleven colours, in either brightness
  when:  the editor is open
  then:  the app bar's actions, the strip's actions and the formatting row's
         toggles are all derived from that colour, and none of them is the
         scheme's grey or the scheme's accent

- given: the same note
  when:  a control is read
  then:  its icon clears 4.5:1 against its own fill, and its fill is a
         visible step above the bar it sits on

- given: a note with no colour
  when:  the editor is open
  then:  every control looks as it does today

- given: a note in the trash, or one sync has frozen
  when:  its disabled controls are drawn on a coloured note
  then:  they still read as not pressable
```

- `control_chrome_contrast_test.dart` gains the coloured cases: every swatch
  crossed with both brightnesses, for the action fill and the toggle fill,
  and it fails on today's code.
- The claim in `AppTheme._actionStyle`'s doc comment about a fixed
  near-surface fill is corrected in the same pass, and `ADR-0033`'s account
  of what wears a note's colour is checked against what now does.
- `fvm flutter analyze` clean and `fvm flutter test` green.
- Seen by hand on a coloured note in both brightnesses.

# Evidence

- User report against the shipped app, 2026-08-25, with screenshots of
  Google Keep in both brightnesses: a green note and a dark red one, each
  with the app bar's and the bottom row's controls tinted to the note
- `flutter/lib/src/material/app_bar.dart` — `actionsPadding` falls back to
  `defaults.actionsPadding`, which is `EdgeInsets.zero` (Flutter 3.32.0)
- `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart` —
  the body's `EdgeInsets.symmetric(horizontal: 16)`, and an `AppBar` with no
  `actionsPadding`
- `frontend/lib/notes/presentation/note_editor/widgets/editor_bottom_bar.dart`
  — the strip's `EdgeInsets.symmetric(horizontal: 12, vertical: 8)`
- `frontend/lib/core/theme/app_theme.dart` — `_actionStyle` fills with
  `colours.surfaceContainerHighest` and `_toggleStyle` with
  `colours.secondaryContainer`; neither takes a note colour
- `frontend/lib/core/theme/note_palette.dart` — `barSurfaceOf`, the 0.07
  step and the reasoning that fixed it
- `frontend/test/core/control_chrome_contrast_test.dart` — the pairs that
  are held today, all of them uncoloured
- `doc/adr/0033-note-colour-is-a-hex-rendered-per-brightness.md` — a note's
  colour is a hex on the record, rendered per brightness
