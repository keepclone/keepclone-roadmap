# Plan

# Analysis

## What the app bar does today

`note_editor_screen.dart` builds the editor's `AppBar` with `actions:
[_PinAndArchive, ChecklistMenu]` and no `actionsPadding`. Flutter 3.32.0
falls back to `defaults.actionsPadding`, which is `EdgeInsets.zero`
(`material/app_bar.dart:944`), so the trailing action's 48dp box ends on the
screen edge. The body is inset 16 and the strip pays 12 + the 4 an M3
`IconButton` leaves inside its own box.

## What the colour reaches today, and what it does not

`_buildScreen` resolves `noteColour` once from `NotePalette.surfaceOf` and
hands it to three places: `Scaffold.backgroundColor`,
`AppTheme.editorAppBarBackground` and `_StripSurface`. Both bars then take a
step *off* that colour through `AppTheme.barSurface(colours, noteColour:)`
→ `NotePalette.barSurfaceOf`, which blends `onSurface` in at 0.07.

The controls take nothing. `AppTheme._actionStyle` fills with
`colours.surfaceContainerHighest` and `_toggleStyle` with
`colours.secondaryContainer`; neither has a parameter to read a note colour
through. Four call sites reach them:

```yaml
roundedActions:       _PinAndArchive (note_editor_screen.dart:772)
                      ChecklistMenu (checklist_menu.dart:59)
circularActions:      EditorBottomBar (editor_bottom_bar.dart:163)
formattingToggles:    MarkupToolbar.build (markup_toolbar.dart:82)
litFormattingToggle:  _FlashOnPressState.build (markup_toolbar.dart:393)
```

`_BlockStyleButton` (`markup_toolbar.dart:271`) restates the toggle's
foreground pair by hand, because its "icon" is a `Text` and an `IconButton`
states its foreground on an `IconTheme` a `Text` never reads.

## Why the rung has to move rather than be added

Measured on this app's scheme, over all eleven swatches in both
brightnesses:

```yaml
onSurface over a 0.07 blend:  4.545 worst (Fog, dark) / 7.253 (Peach, light)
onSurface over a 0.08 blend:  4.459 worst (Fog, dark)      -- under 4.5
step of a 0.035 blend:        0.0293 worst (Peach, light)  -- the floor
                              the project already calls invisible is 0.0495
```

So 0.07 is the ceiling and the floor of one rung. Three visible surfaces —
note, bar, control — cannot all hold 4.5:1 on this palette. The maintainer's
Keep screenshots settle which one goes: on a coloured note Keep's bars wear
the note's colour flat, and a background image shows *through* them.

# Implementation Strategy

**One rung, moved from the bar to the control.** `NotePalette.barSurfaceOf`
keeps its formula, its 0.07, its ceiling argument and its whole doc comment,
and is renamed `controlSurfaceOf` because its subject changes. Nothing about
the colour maths is invented; what changes is who calls it.

**The bars go transparent rather than painting the note's colour.** Same
pixels today, because `Scaffold` wraps its whole layout — `appBar` and
`bottomNavigationBar` included — in a `Material` of its `backgroundColor`
(`material/scaffold.dart:3156`), which is already the note's colour. It is
what a background image will need later, at no cost now.

**One fill for every filled control**, resolved in one helper on `AppTheme`
-- `controlSurface`, public beside `barSurface` -- and shared by
`_actionStyle` and `_toggleStyle`: the scheme's
`surfaceContainerHighest` when the note has no colour, `controlSurfaceOf`
when it has. The two styles keep their existing difference — an action is
filled the whole time, a toggle only while selected — and stop differing in
*which* colour they fill with.

**`noteColour` travels as a parameter**, the way `_StripSurface` already
takes it. A scoped `Theme` over the editor is what ADR-0033 rejected: it
would recolour every dialog, sheet and pushed route the editor opens,
including the palette.

Shapes rejected on the way:

```yaml
a tonal palette seeded from the note (what Keep does):
  rejected: rendered over all eleven and shown to the maintainer -- Chalk
    turns navy, Mint and Sage turn neon, the step vanishes on Coral, Peach,
    Sand and Fog in light, and Fog falls to 3.99:1 in dark. It also means a
    second colour system in an app that has one.
a lightness step on the note's own colour:
  rejected: the step swings with how light the swatch already is (Sand 1.03
    against Coral 1.18 in light) and Sage, Fog and Sand miss 4.5:1 in dark.
a fixed neutral behind a lit style toggle (what Keep draws):
  rejected: measured against the palette, surfaceContainerHighest sits
    inside the invisible band of Fog, Blossom and Clay in light and Dusk in
    dark -- "on" would be unsayable on four of the eleven.
lowering the icon bar to WCAG's 3:1 for non-text components:
  rejected: not needed once the bar stops taking a rung, and it would lose
    the guard that catches a role like `outline` at 4.05:1.
```

**A disabled control keeps its fill exactly where the fill is derived from
what is behind it.** `_actionStyle`'s doc comment drops the fill because
"any fixed near-surface fill is the wrong one half the time" — true on an
uncoloured note, where the strip is two colours depending on the scroll;
false on a coloured one, where the strip is now always the note. So
uncoloured keeps today's answer and coloured keeps the pill and dims the
icon, which is what Keep draws. The dimmed icon is not held to 4.5:1: WCAG
exempts inactive components, and the measured worst is 3.946 (Peach, light)
and 3.447 (Fog, dark).

# Files to Modify

```yaml
frontend/lib/core/theme/note_palette.dart:
  barSurfaceOf -> controlSurfaceOf, _barStep -> _controlStep, and the doc
  comment's subject changes from "a bar over a note" to "a control on a
  note". The ceiling argument and its numbers are unchanged and stay.

frontend/lib/core/theme/app_theme.dart:
  barSurface loses its noteColour parameter -- it is now only ever asked
  about an uncoloured note. editorAppBarBackground answers transparent in
  both states when there is a note colour. circularActions, roundedActions,
  formattingToggles and litFormattingToggle each take {Color? noteColour}
  and pass it down. _actionStyle and _toggleStyle resolve their fill from
  one new helper, controlSurface -- public rather than private, beside
  barSurface and for the same reason: it is the decision
  control_chrome_contrast_test.dart holds. _toggleStyle's selected
  foreground becomes onSurface, so both of its states share one foreground.

frontend/lib/notes/presentation/note_editor/note_editor_screen.dart:
  actionsPadding on the AppBar. noteColour handed to _PinAndArchive,
  ChecklistMenu, EditorBottomBar and MarkupToolbar. _PinAndArchive takes it
  and passes it to roundedActions. _StripSurface paints transparent
  whenever noteColour is non-null, in both of its states.

frontend/lib/notes/presentation/note_editor/widgets/checklist_menu.dart:
  a noteColour parameter, passed to roundedActions.

frontend/lib/notes/presentation/note_editor/widgets/editor_bottom_bar.dart:
  a noteColour parameter, passed to circularActions. It sits beside the
  existing `colour` hex, which stays and keeps its own job.

frontend/lib/notes/presentation/note_editor/widgets/markup_toolbar.dart:
  a noteColour parameter, used at build and threaded to _MarkupButtons for
  the sake of the two _FlashOnPress controls, which build their own theme.
  _BlockStyleButton's label becomes onSurface in both states, which is what
  removes the pair it was restating by hand.

frontend/test/core/control_chrome_contrast_test.dart:
  the bar pairs become control pairs; the coloured cases are added; the lit
  toggle's pair stops being secondaryContainer.

frontend/test/notes/note_editor_screen_test.dart:
  the two coloured-bar tests are inverted; the uncoloured ones are not
  touched. The app bar's ruler is held here.

frontend/test/notes/markup_toolbar_test.dart:
  the lit fill and the label colours follow _toggleStyle.

frontend/test/notes/editor_bottom_bar_test.dart:
  the strip's controls on a coloured note.

doc/adr/0033-note-colour-is-a-hex-rendered-per-brightness.md:
  the paragraph under "The palette, and how far the colour reaches" says the
  bar's step is derived off the note's colour. That is what this reverses,
  and it is corrected here rather than left to contradict the code. r7 --
  the maintainer's claim that the colour reaches the whole editor screen --
  is unchanged and is more true afterwards, not less.

frontend/doc/architecture/editor-screen.md:
  "Each bar paints a surface exactly while the note runs under it" -- the
  heading itself is false for a coloured note now. The chrome paragraphs
  under "The editor's bottom bar" that argue the neutral fill and the
  dropped disabled fill, and "_BlockStyleButton colours its own label".
```

# Task Checklist

1. Establish the baseline: run the analyzer and the frontend suite before
   the first edit, and note what is already failing.
2. Rename `barSurfaceOf` to `controlSurfaceOf` and rewrite its doc comment
   to be about a control rather than a bar.
3. Give `AppTheme` one private control-fill helper, and route `_actionStyle`
   and `_toggleStyle` through it. Take `noteColour` on the four builders.
4. Make `editorAppBarBackground` and `_StripSurface` paint nothing on a
   coloured note, and drop `barSurface`'s `noteColour` parameter.
5. Thread `noteColour` from `_buildScreen` to the four control groups.
6. Add `actionsPadding` to the editor's `AppBar`.
7. Extend `control_chrome_contrast_test.dart` with the coloured cases and
   watch it fail on the code as it stood at step 1.
8. Invert the two coloured-bar tests in `note_editor_screen_test.dart` and
   add the app bar's ruler.
9. Follow the toggle change through `markup_toolbar_test.dart` and the
   strip through `editor_bottom_bar_test.dart`.
10. Correct ADR-0033's paragraph and the three passages in
    `editor-screen.md`, and the doc comment in `_actionStyle`.
11. Run the done gate. See it by hand on a coloured note in both
    brightnesses.

## What each test has to prove

Claims, not recipes — how to isolate each is whoever writes the test's.

```yaml
- an icon on a control clears 4.5:1 against its own fill, for all eleven
  swatches in both brightnesses
- a control's fill is a visible step over the note it sits on -- a bigger
  luminance gap than surface-to-surfaceContainerLow, which is the band this
  project already calls invisible
- neither bar paints anything on a coloured note, in either scroll state
- the screen still wears the note's colour end to end while that is true
- an uncoloured note's bars still paint their scrolled-under band
- every control on an uncoloured note keeps today's fill, except a lit
  style toggle
- the H1/H2/Aa labels wear the same foreground as the glyphs beside them
- a flash wears the fill a live toggle wears
- a disabled control on a coloured note keeps its fill; on an uncoloured
  one it paints none
- the trailing app bar action's fill ends on the note's own inset
```

# Boundaries

```yaml
do_not_touch:
  - NotePalette.surfaceOf, _derivedDark, parse, hexOf and the swatch table.
    What a note *stores* and how it renders is ADR-0033's record half and
    nothing here reaches it.
  - AppTheme.barSurface's surfaceContainerHigh role, and the uncoloured
    scrolled-under band at either end. It is F048's and F056's and it stays
    exactly as it is; only the coloured case changes.
  - scrolledUnderElevation: 0 on the editor's AppBar. It is what makes the
    two bars paint the same colour, and it is load-bearing for the
    uncoloured case that remains.
  - _CopyStrip and the attention notice (note_editor_screen.dart:1076,
    :1130). They are panels inside the note's body, not controls, and they
    stay on scheme roles.
  - scrolledUnderEdge, controlGroupDivider, liftedLine, noteCaret,
    noteCheckbox, noteDragHandle, checkedLineOpacity.
  - EditorBottomBar.colour, the hex the palette sheet opens on. The new
    noteColour is a second thing and does not replace it.
  - SayWhyDisabled, TrashActions, omittedAdditions, and which controls are
    disabled in which state. This task changes how a disabled control looks
    and nothing about when it is one.
  - the notes list, labels, settings and every sheet the editor opens.
    Nothing has been decided about how those should look on a colour.
  - ThemeData.iconButtonTheme. A global one would fill every icon button in
    the app; each group wraps its own, and that is the point.

must_not_introduce:
  - material_color_utilities, or any second colour system. The pill is the
    0.07 blend this project already argued for.
  - a scoped Theme over the editor carrying the note's colour. ADR-0033
    rejected it by name.
  - a new foreground token. onSurface and onSurfaceVariant are the two
    roles the chrome has and they stay the two.

must_not_change:
  - the uncoloured screen, in anything but the lit style toggle. That is the
    one exception the acceptance criteria name, and everything else there is
    held.
```

# Definition of done

```sh
cd frontend && fvm dart format .
cd frontend && fvm flutter analyze                        # no issues
cd frontend && fvm flutter test                           # all green

# the rung moved: nothing anywhere still calls it a bar surface
grep -rn "barSurfaceOf" frontend/lib frontend/test frontend/doc doc
                                                          # returns nothing

# the editor's chrome no longer reaches for the app's accent
grep -rn "secondaryContainer" \
  frontend/lib/core/theme frontend/lib/notes/presentation/note_editor \
  | grep -v '///'
                                                          # returns nothing

# the ruler exists
grep -n "actionsPadding" \
  frontend/lib/notes/presentation/note_editor/note_editor_screen.dart
                                                          # returns one line

# the new name landed where the reasoning lives
grep -n "controlSurfaceOf" frontend/lib/core/theme/note_palette.dart
                                                          # returns it
```

By hand, and not mechanical: a coloured note in both brightnesses, scrolled
far enough that the note passes under both bars — no band at either end, and
the controls a visible step above the note.

# Risks

```yaml
- risk: a transparent bar shows black rather than the note
  why_not: Scaffold wraps its whole layout, appBar and bottomNavigationBar
    included, in a Material of its backgroundColor (material/scaffold.dart
    :3156), which _buildScreen already sets to the note's colour
  shows_as: a black band where the bar is, on any coloured note

- risk: the widget tests read Material.color and BoxDecoration.color, which
    now come back transparent and prove nothing on their own
  shows_as: a test that passes while the screen is black -- the claim to
    hold is that the screen paints the colour *and* neither bar paints over
    it, which takes both halves

- risk: _StripSurface's AnimatedContainer crosses translucent colours while
    a colour is being added or cleared
  shows_as: a flicker at the foot of the note when the palette is used;
    kThemeChangeDuration is short and the note under it is the same colour,
    so it should be invisible -- worth a look by hand rather than a test

- risk: a lit toggle and an enabled action now share one fill, and on an
    uncoloured note they are the same colour where they used to differ
  shows_as: nothing on screen, because the action row and the formatting row
    are alternatives and never on screen together -- but it is the reason
    the uncoloured criterion had to be amended rather than held

- risk: an imported hex outside the eleven is not covered
  note: a bar over a hue-60 derived dark already reads 4.121:1 today and
    nothing tests it. It is pre-existing and out of scope here; the control
    fill inherits the same gap. Worth its own task.
```
