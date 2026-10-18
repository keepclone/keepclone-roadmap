# Plan — B197

Prepared under the v2.1 lead on 2026-10-18 against `90cdd41f`. The rule
itself was decided by the maintainer on 2026-10-06 (`10-description.md`,
"Decided"); the rows below are what preparation added or carried, each
taken as the default.

## Open to veto

| # | Default taken | Why | The other choice |
|---|---|---|---|
| V1 | Dark starts at lightness 0.20 | Every hue but the yellows (55-80) paints exactly as today, inside Keep's own dark band (0.15-0.32); the yellows move down by at most about 0.015 | Another start, such as 0.18, which darkens every imported dark |
| V2 | The control step stays 0.07 | The eleven are tuned to it (Fog in dark at 4.54:1); changing it is a palette change, not this fix | A smaller step, which the eleven would have to be re-measured for |
| V3 | `surfaceOf(colour, ColorScheme colours)` replaces `surfaceOf(colour, Brightness)` | The rule depends on the scheme's `onSurface`, as `controlSurfaceOf` already does; the `colour` slice may reach nothing, so it cannot read `AppTheme` itself | Keep `Brightness` and add `onSurface` as a third parameter; or read `AppTheme` from `NotePalette` (an edge the slice forbids) |
| V4 | Only `onSurface` on `controlSurfaceOf(fill)` bounds the search | It is the pair the test holds and the one rule the maintainer chose; it also bounds `onSurface` on the fill | Also bound `onSurfaceVariant` (T108's ink) now, before T108 has settled what it owes |
| V5 | "No further than needed" means: the painted lightness is within 0.01 of where the colour starts to read | A colour is 8 bits a channel, so an exact boundary does not exist; 0.01 is below what the renderings show as visible | An exact search to the 8-bit step |
| V6 | The search computes on every draw; no cache | It runs only for a hex outside the eleven, and a bisection of about 20 steps is microseconds | A memo keyed by hex and brightness |
| V7 | Frames come from a throwaway widget test over the real `NoteCard` and `NoteEditorScreen` (as B110's did), into `artifacts-<sha>/`; a device frame is owed to the next device batch | The colour was chosen already; the frames confirm the real widgets draw it, and no emulator is held for this task | Device screencaps, waiting for an emulator |
| V8 | ADR-0033: r4 becomes the rule as a `preference` claim (owner user), and its measurement a new `empirical` claim r9 whose evidence is the colour test; the rejected options move into `alternatives`; `revised:` and a `## Revisions` entry are added | The maintainer chose the rule from renderings over five options, so a later agent should escalate it, not re-derive it; the numbers are a measurement | Keep r4 one `empirical` claim, reworded |
| V9 | B197 does not wait for B198 | The two edit different files and neither needs the other's code; B198 makes the icons draw the pair B197 holds | Land B198 first, so B197's frames show the icons in their final ink |

No row is a signal: nothing a note stores changes, the eleven (r6) and
the editor-wide colour (r7) are untouched, and the r4 revision follows
the maintainer's 2026-10-06 decision.

## Analysis

```yaml
what paints a note's colour, at 90cdd41f:
  mobile/lib/notes/colour/note_palette.dart
    104-112 surfaceOf(colour, brightness): null -> null; table hit ->
            swatch.light | swatch.dark; parse; light -> parsed as sent;
            dark -> _derivedDark(parsed)
    130-134 controlSurfaceOf(fill, colours): onSurface at 0.07 over fill
    153-171 _derivedDark: HSL lightness set to _darkLightness (0.20)
callers of surfaceOf:
  mobile/lib/notes/list/widgets/note_card.dart:313-316   the card's fill
  mobile/lib/notes/list/widgets/note_card.dart:355       tiles' rung
  mobile/lib/notes/editor/note_editor_screen.dart:722-725 screen + rung
  mobile/lib/notes/colour/note_colour_sheet.dart:121     swatches only
  tests: note_palette_contrast_test.dart:28,68;
         note_editor_colour_test.dart:282 (_surface helper);
         note_card_collage_test.dart:122,224
where an imported colour comes from:
  nowhere in this repository yet. No Keep note sends one (Keep's
  palette is closed; ADR-0033 r6). A v3 importer, a future picker or
  another client writing the field reaches a phone through sync; the
  core hands the hex back verbatim.
how the shell derives today:
  light: the hex as sent; no bound
  dark:  hue and saturation kept, lightness set to 0.20; T098's test
         holds the text there at every hue and names the control's
         known miss at hues 55-75
no test pins an imported colour's light value (grep for a hex outside
  the eleven under mobile/test: none)
```

A probe on paper (Python, the app's two `onSurface` values, the 0.07
step, 8-bit rounding) found what the rule needs:

```yaml
contrast against lightness, at fixed hue and saturation:
  one-way in both brightnesses after 8-bit rounding, every hue at 1
  degree - so a bisection between the start and 1 (light) or 0 (dark)
  finds the one boundary
light, fully saturated, the lightness the button needs:
  blue (240): about 0.74   red (0): about 0.63   yellow, green: as sent
dark: only hues about 55-80 move below 0.20, the lowest about 0.187
the probe's ratios differ from T098's Dart run by about 0.01; the
  executor measures in Dart, never from this table
```

## Implementation Strategy

One private function in `NotePalette` answers both brightnesses for a
colour outside the eleven: given the parsed colour and the scheme, it
returns the parsed colour itself if `onSurface` already clears 4.5:1
on `controlSurfaceOf` of it; otherwise it keeps the colour's HSL hue
and saturation and searches lightness from the start toward 1 (light)
or 0 (dark) for the closest value whose **painted** colour clears.
Light starts at the colour as sent; dark starts at 0.20.

- **Return `parsed` unchanged when it reads in light.** Going through
  `HSLColor` and back can move a channel by one; "paints exactly as
  sent" must be the same `Color`.
- **Test the painted colour, not the HSL value.** The check runs on
  the `Color` that will be returned, after rounding, so the result
  clears by construction.
- **The search always ends:** at lightness 1 in light and 0 in dark
  every colour clears.
- `surfaceOf` takes the `ColorScheme` (V3). The brightness comes from
  `colours.brightness`; every caller already holds the scheme.

Rejected on the way: a fixed light floor or a fixed light lightness,
white text, recording the cost, dark at 0.18, no rung on a derived
fill (the description's table; the maintainer's 2026-10-06 call). A
cache (V6). A second ink in the search (V4).

## Files to Modify

```yaml
mobile/lib/notes/colour/note_palette.dart:
  surfaceOf takes ColorScheme; _derivedDark and _darkLightness give way
  to one function and a named dark start; docs: step 3 of surfaceOf,
  the class doc where it says what light paints, the reason the button
  is the bound
mobile/lib/notes/list/widgets/note_card.dart:      pass the scheme
mobile/lib/notes/editor/note_editor_screen.dart:   pass the scheme
mobile/lib/notes/colour/note_colour_sheet.dart:    pass the scheme
mobile/test/notes/colour/note_palette_contrast_test.dart:
  the imported-colour tests in both brightnesses over the grid; drop
  _knownControlMisses; the as-sent and moved-colour claims; the file
  doc says what is now held
mobile/test/notes/editor/note_editor_colour_test.dart: _surface helper
mobile/test/notes/list/note_card_collage_test.dart:   two calls
doc/adr/0033-note-colour-is-a-hex-rendered-per-brightness.md:
  r4 and r9 (V8), the table row, the prose of "The eleven render from
  a table...", "Cost accepted" (a derived colour is not the one sent),
  alternatives, revised, ## Revisions; fold in the stale path
  core/theme/note_palette.dart -> mobile/lib/notes/colour/note_palette.dart
mobile/doc/architecture/editor.md:
  "The note's colour": the surfaceOf signature (line 1450) and one
  sentence on what a colour outside the eleven paints
```

## Task Checklist

1. Check the assumptions below against the tree; a broken one is a
   line in `40-log.md`.
2. Draw the "before" frames at the base (V7): `#0000FF` and `#800080`
   in light, `#FFFF00` in dark, card and editor, `AppTheme.light` and
   `AppTheme.dark`, real Roboto and Material Icons.
3. Write the tests first and see them red on today's code. Each claim,
   in both brightnesses unless named:
   - over every hue 5 degrees apart, at full and half saturation and at
     source lightnesses from dark to pale, plus `#0000FF`, `#800080`,
     `#000000` and `#FFFFFF`: `onSurface` on the painted fill clears
     4.5:1, and `onSurface` on `controlSurfaceOf` that fill clears
     4.5:1; a failure names hue, saturation, source lightness and ratio
   - light: `#FFFF00` and `#CDE7FF` paint exactly the parsed colour
   - dark: a hue that reads at 0.20 (blue, 240) paints exactly what
     lightness 0.20 gave before
   - a colour that moves keeps its hue (within 2 degrees) and
     saturation (within 0.02), and the lightness 0.01 back toward its
     start misses on the control (V5)
   - the eleven still paint their table values in both brightnesses,
     and the existing swatch contrast test still holds unchanged
4. Change `NotePalette` and its callers.
5. Revise ADR-0033 under `doc/adr/00-RULES.md` (V8) and
   `mobile/doc/architecture/editor.md`.
6. Draw the "after" frames, same set, into the same
   `artifacts-<sha>/`; name each in `50-result.md` with what it shows.
7. Run the Definition of done.

## Boundaries

- **The eleven do not move.** `NotePalette.swatches`, their light and
  dark values and the table lookup in `surfaceOf` stay as they are; a
  swatch never reaches the new function.
- **`controlSurfaceOf` and `_controlStep` stay as they are** (V2).
- **Nothing a note stores changes.** No write path, no `hexOf` change,
  no normalising in `parse`; `parse` still returns null for anything
  not `#RRGGBB`, and such a value still paints nothing (r5).
- **No ink changes.** Text stays `onSurface`; the buttons' icon colour
  is `B198`'s (`_Pill`, `_Circle`); `onSurfaceVariant` on a coloured
  note is `T108`'s (`checked_section.dart`, `checklist_row.dart`,
  `dragging_row.dart`); the card's `_PlayIcon` is `B199`'s. None of
  those widgets is edited here.
- **The colour sheet shows the same eleven**, painted as today; it
  only changes its call.
- **The `colour` slice reaches nothing**: no import of `app_theme.dart`
  or any other slice from `lib/notes/colour/`.
- **`frontend/` is not touched**, nor `core/`.
- **No new dependency.**
- **ADR-0033's r6 and r7 (the maintainer's preference claims) are not
  edited**, nor the claim text of r1-r3, r5 and r8. r2 is read with the
  new rule in the table row and the derivation prose, not reworded;
  the stale path is fixed in the prose only.

## Definition of done

Product checks, from `doc/toolbox.md` and `mobile/CLAUDE.md`:

```bash
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test test/notes/colour/note_palette_contrast_test.dart
cd mobile && fvm flutter test
cairn arch check
cairn adr check
```

Assumptions about the tree, to check before the first edit:

- `surfaceOf(` is called from exactly the four `lib/` sites and three
  test files the Analysis lists.
- `_derivedDark` and `_darkLightness` are read nowhere outside
  `note_palette.dart`.
- No test under `mobile/test/` pins a colour outside the eleven to its
  hex as sent in light.
- `_knownControlMisses` exists only in
  `note_palette_contrast_test.dart`.
- Nothing in `doc/` or `mobile/doc/` but ADR-0033 and `editor.md:1450`
  states what a colour outside the eleven paints.
- ADR-0033 has no `revised:` field and no `## Revisions` section yet,
  and nothing rests on `ADR-0033#r4` (`cairn adr rests-on`).

## Risks

- **A colour that reads in light is moved anyway**, by a round trip
  through `HSLColor`. The as-sent claim in step 3 shows it.
- **The search returns a lightness whose painted colour misses**, by
  checking the HSL value before rounding. The grid claim shows it.
- **Hue drifts on a moved colour** at very low saturation, where HSL
  hue is unstable. The hue claim names saturation, so a failure there
  says where; a grey (saturation 0) has no hue to keep.
- **A widget test elsewhere relied on `surfaceOf(…, Brightness)`.**
  The analyzer finds every call; the Analysis lists the ones known.
- **Card and editor draw different shades of one note**, if one caller
  passes a different scheme. Both read `Theme.of(context).colorScheme`;
  the frames show both.
- **T108, landing later, finds `onSurfaceVariant` misses on a lifted
  light fill.** That is T108's to settle; this task neither checks nor
  promises that ink (V4).
