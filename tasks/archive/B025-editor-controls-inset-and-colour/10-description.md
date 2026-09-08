# Line the editor's controls up with the note, and colour them with it

# Abstract

The app bar's actions run to the screen edge instead of the note's ruler,
and every control the editor shows stays grey on a coloured note while the
bars over it paint a band the note is not wearing.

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
`colours.secondaryContainer`, both read straight off the scheme, so on a
green note the pin, the archive, the checkbox menu, the add, the colour,
the formatting, the undo, the redo and the overflow are nine grey pills on
green — and an amber `secondaryContainer` behind a lit style toggle is a
second unrelated colour on top of that.

**The bar over a coloured note is the third defect, and it is what makes
the other two soluble.** `F048` and `F056` gave both bars a step off the
note's colour so that "the note runs on under here" survives the colour.
Measured against Google Keep, that step should not be there at all: on a
coloured note Keep's app bar and bottom strip wear the note's own colour
flat, in both brightnesses, and only the controls on them are a step above
it. The reason is not taste — it is what a background image will need. Keep
paints an image behind the whole screen and the bars *show* it rather than
covering it, and a bar that paints an opaque step could not.

The measurement says the same thing from the other end. `barSurfaceOf`'s
0.07 is simultaneously the ceiling and the floor of the whole budget: in
dark, Fog reads 4.545:1 at 0.07 and 4.459:1 at 0.08, so nothing above it
holds 4.5:1; in light, halving it to 0.035 leaves Peach a luminance gap of
0.029 against the 0.049 the project already calls a band nobody can see.
There is room on a coloured note for exactly one rung, and today the bar is
spending it. **So the rung moves**: the bars stop stepping, and the step
becomes the control's.

# Goal

**One ruler down the right of the editor, one colour across everything on
it, and one rung — on the controls, not on the bars.**

The app bar's actions end where the note's text ends: the trailing control's
*fill* lands on the same 16 the body and the strip already use, which is
`actionsPadding` of 12 given the 4 the button leaves inside its own box.

On a note with a colour, both bars paint nothing in every scroll state, so
what shows through them is whatever the screen behind is painting — the
colour today, an image later. On a note with none, both keep today's
scrolled-under band exactly.

Every control the editor draws resolves its fill from the note's colour when
it has one and from the scheme when it does not — the app bar's rounded
actions, the strip's circular ones, and the formatting row's toggles when
they are on. The fill is `NotePalette`'s existing 0.07 step, moved off the
bar and onto the control: one expression, every swatch clear of 4.5:1 in
both brightnesses, and a visible step over the note.

A style toggle that is on wears that same fill rather than the app's amber
accent. A fixed neutral was the first answer, from Keep's own screenshots,
and it is measurably wrong on this palette: `surfaceContainerHighest` lands
inside the invisible band of Fog, Blossom and Clay in light and of Dusk in
dark, which would leave "on" unsayable on four of the eleven.

A disabled control on a coloured note keeps its fill and dims its icon, the
way Keep draws it. It drops the fill only where the fill is *not* derived
from what is behind it — that is, on an uncoloured note, where the strip is
still two colours depending on the scroll and a fixed near-surface fill is
the wrong one half the time.

# Acceptance Criteria

```yaml
- given: any note in the editor
  when:  the app bar is drawn
  then:  the trailing action's fill ends on the same vertical line the
         note's text and the bottom strip's last control end on

- given: a note with one of the eleven colours, in either brightness
  when:  the note is scrolled under either bar
  then:  neither bar paints anything of its own, in either scroll state,
         and what shows is what the screen behind them paints

- given: the same note
  when:  the editor is open
  then:  the app bar's actions, the strip's actions and a lit formatting
         toggle are all derived from that colour, and none of them is the
         scheme's grey or the scheme's accent

- given: the same note
  when:  a control is read
  then:  its icon clears 4.5:1 against its own fill, and its fill is a
         visible step above the note

- given: a note with no colour
  when:  the editor is open
  then:  every control looks as it does today, except a lit style toggle,
         which is neutral rather than amber

- given: a note in the trash, or one sync has frozen
  when:  its disabled controls are drawn
  then:  on a coloured note they keep their fill and dim their icon, and on
         an uncoloured one they paint no fill, as today
```

- `control_chrome_contrast_test.dart` gains the coloured cases: every swatch
  crossed with both brightnesses, for the control fill, and it fails on
  today's code.
- The claim in `AppTheme._actionStyle`'s doc comment about a fixed
  near-surface fill is corrected in the same pass, and `ADR-0033`'s account
  of what wears a note's colour is corrected with it — its statement that
  the bar's step is taken off the note's colour is what this reverses.
- `fvm flutter analyze` clean and `fvm flutter test` green.
- Seen by hand on a coloured note in both brightnesses.

# Evidence

- User report against the shipped app, 2026-08-25, with screenshots of
  Google Keep in both brightnesses: a green note and a dark red one, each
  with the app bar's and the bottom row's controls tinted to the note
- Maintainer's Keep screenshots, 2026-09-08, `bar_surface_with_bg/`: a
  Mint-dark note and a Coral-light one whose strip wears the note's colour
  flat with no band, whose greyed markup button keeps its pill while its
  glyph fades, and a note with a background image whose bottom strip shows
  the image through the controls' translucent fills
- Measured on this app's own scheme, 2026-09-08: at 0.07 the worst icon is
  Fog at 4.545:1 in dark and Peach at 7.253:1 in light, and the smallest
  step over a note is 0.0134 in dark and 0.0575 in light — against
  invisibility floors of 0.0045 and 0.0495. At 0.08 Fog falls to 4.459:1;
  at 0.035 Peach's step falls to 0.0293
- Measured for the fixed-neutral toggle: `surfaceContainerHighest` sits
  0.0067 from Fog, 0.0294 from Blossom and 0.0075 from Clay in light, and
  0.0055 from Dusk in dark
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
