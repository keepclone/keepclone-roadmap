# Result — B197

Branch `fix/B197-readable-text-on-an-imported-colour`, tip `f345b96d`,
cut from `90cdd41f`. Committed on the branch under the lead's
permission; not pushed. Under the lead's brief, the status changes
(`roady task start` / `review`) are the lead's and were not run here.

## Commit

```text
fix(notes): keep a note readable on any imported colour, in light and dark

A colour outside the eleven painted as sent in light, so pure blue put
the text at 2.00:1, and at a fixed lightness of 0.20 in dark, which left
a control's icon under 4.5:1 on strong yellows. Such a colour now keeps
its hue and saturation and moves its lightness only as far as onSurface
on a control over it needs to clear 4.5:1: from the colour as sent in
light, from 0.20 in dark. The rule is the maintainer's of 2026-10-06;
ADR-0033 records it as r4 (preference) and the measurement as r9.

Closes B197
```

## For the maintainer: the ADR-0033 revision

ADR-0033 is revised (2026-10-18) to write down the rule you decided on
2026-10-06. Please read it at the accept:

```yaml
r4:  was an empirical claim (0.20 in dark, sized for text); now a
     preference claim, owner user: one rule in both brightnesses - keep
     hue and saturation, move lightness only as far as onSurface on a
     control needs to clear 4.5:1, from the colour as sent in light and
     from 0.20 in dark
r9:  new, empirical: the control is the bound, the move always ends,
     the measured numbers; evidence is the colour test
alternatives: the six options the description rejected, plus "as
     sent in light, fixed 0.20 in dark"
prose: "The eleven render from a table..." restated as the rule; the
     table row; "Cost accepted"; the stale path core/theme/... fixed to
     mobile/lib/notes/colour/note_palette.dart
untouched: r1-r3, r5-r8 claim text (r6 and r7 included)
added: revised: [2026-10-18] and a ## Revisions entry
```

## Summary

`NotePalette.surfaceOf` now takes the `ColorScheme` instead of a
`Brightness` (V3): the rule needs the scheme's `onSurface`, and the
colour slice may not read `AppTheme`. A hex outside the eleven goes
through one private function, `_readable`: in light it returns the
parsed colour itself if `onSurface` clears 4.5:1 on `controlSurfaceOf`
it; in dark it starts at lightness 0.20. Otherwise it halves the
lightness interval toward 1 (light) or 0 (dark), checking the colour as
painted (8 bits a channel), to 0.001. The eleven still come from the
table. Nothing a note stores changes.

## Acceptance Criteria

**1. One function, both brightnesses; the eleven from the table;
nothing stored changes.** `surfaceOf` -> table hit, else `parse`, else
`_readable(parsed, colours)` (`note_palette.dart`). Test "in light/dark,
every swatch paints Keep's own value" is green; red under mutation 9
(table skipped in dark). No change to `parse`, `hexOf`, any write path
or the core (`git diff --stat 90cdd41f -- core frontend
mobile/packages` is empty).

**2. Grid test, no known-miss set, red on today's code.** Hues every 5
degrees, saturation 1.0 and 0.5, source lightness 0.1 to 0.9, plus
`#0000FF`, `#800080`, `#000000`, `#FFFFFF` - 1012 colours each
brightness. Text on fill and `onSurface` on control >= 4.5:1; a failure
names hue, saturation, source lightness, hex and ratio.
`_knownControlMisses` is gone. Measured at the tip (throwaway measure
over the same grid):

| | colours moved | lowest text | lowest control |
|---|---|---|---|
| light | 512 of 1012 | 5.00:1 | 4.50:1 |
| dark | 33 of 1012 | 5.17:1 | 4.50:1 |

Red on today's rule (signature change only, rule unchanged): light text
(`#330000` at 1.07:1, ...), light control, dark control (hue 55 at
4.47:1, 60 at 4.12, 65 at 4.22, 70 at 4.33) - 4 of 13 tests failed.

**3. As sent / at 0.20 / moves only as far as needed.** Green:

```yaml
light, paints exactly the parsed colour:   '#FFFF00' (control 13.91:1),
                                           '#CDE7FF' (11.76:1)
dark, '#0000FF' paints HSL L 0.20 exactly: '#000066' (control 12.32:1)
moved colours (both brightnesses, whole grid):
  hue within 2 degrees, saturation within 0.02, and lightness 0.01
  back toward the start misses on the control
light, examples:
  '#0000FF' -> '#7C7CFF' L 0.743  text 5.05  control 4.54  (was 2.00 / 1.84)
  '#800080' -> '#F600F6' L 0.482  text 5.10  control 4.53  (was 1.82 / 1.71)
  '#008000' -> '#00A200' L 0.318  text 5.04  control 4.52
  '#FF0000' -> '#FF4444' L 0.633  text 5.03  control 4.50
dark, the yellows (fully saturated source):
  hue 55 L 0.200 (4.52)  60 L 0.186 (4.53)  65 L 0.190 (4.52)
  70 L 0.194 (4.51)  75 L 0.196 (4.54)  80 unmoved (4.51)
  '#FFFF00': '#666600' text 4.69 control 4.12 -> '#5F5F00' 5.20 / 4.53
```

**4. ADR-0033 says what the rule makes true.** Revised as listed above;
`cairn adr check`: no findings.

**5. `editor.md` agrees.** "The note's colour": the signature
`surfaceOf(colour, colours)` and one sentence on what a colour outside
the eleven paints; the rung paragraph says any other colour is moved
until the control clears 4.5:1.

**6. Frames.** See below.

**7. Mobile gate clean.** See Tests.

### Mutations (each run on the contrast test, then reverted)

| # | Mutation in `note_palette.dart` | Result |
|---|---|---|
| 1 | light returns the colour as sent (today's light) | red: light text, light control, blue lifted |
| 2 | dark returns 0.20 unsearched (today's dark) | red: dark control (hue 55 at 4.47) |
| 3 | search returns the last lightness that missed | red: light control (#330000 at 4.49), dark control |
| 4 | search precision 0.05 instead of 0.001 | red: both "stops within 0.01" tests |
| 5 | search bounded by text on the fill, not the control | red: light control (#330000 at 4.03), dark control |
| 6 | no early return: the search runs even when the start reads | red: dark "stops within 0.01" only |
| 7 | light start moved to lightness x 0.99 | red: as-sent test (#FFFF00 painted 0.9882 red), light "stops within 0.01" |
| 8 | dark start 0.18 | red: "paints at 0.20", dark "stops within 0.01" |
| 9 | the table skipped for the eleven in dark | red: "in dark, every swatch paints Keep's own value" |
| - | light start through `HSLColor` and back | green: equivalent on this SDK (no 8-bit colour changes on a round trip; see the log) |

Outputs: the executor's scratchpad, `B197-mutation-1.txt` to `-9.txt`.

## Frames

Directory:
`{keepclone}/roadmap/tasks/B197-imported-colour-readable-in-light/artifacts-f345b96d`

From a throwaway widget test over the real `NoteCard` and
`NoteEditorScreen`, `AppTheme.light` / `AppTheme.dark`, Roboto and
Material Icons from the pinned SDK; not a device. "before" was drawn at
`90cdd41f`, "after" at `f345b96d`. Each `*-compare.png` is today's (left)
beside this change's (right), with the fill and both ratios above it -
start with those:

```text
light, #0000FF:
  .../artifacts-f345b96d/card-blue-light-compare.png
  .../artifacts-f345b96d/editor-blue-light-compare.png
light, #800080:
  .../artifacts-f345b96d/card-purple-light-compare.png
  .../artifacts-f345b96d/editor-purple-light-compare.png
dark, #FFFF00:
  .../artifacts-f345b96d/card-yellow-dark-compare.png
  .../artifacts-f345b96d/editor-yellow-dark-compare.png
```

(`.../` is the directory above.) The single frames are beside them as
`<card|editor>-<colour>-<brightness>-<before|after>.png`, with the
caption in the `.txt` of the same name.

What they show: blue becomes a lighter blue whose text and pills read;
the dark yellow moves from `#666600` to `#5F5F00`, which is hard to
tell apart. Two things to weigh:
- **`#800080` becomes a vivid magenta (`#F600F6`)**, not a muted
  purple: the rule keeps saturation 1.0.
- On the lifted blue, the editor's "A" icon is in a fainter ink than
  the pills' icons - `B198`'s and `T108`'s ink, not touched here.

A device frame is owed to the next device batch (V7).

## Changes

```yaml
mobile/lib/notes/colour/note_palette.dart:
  surfaceOf(colour, ColorScheme colours); _readable, _whereItReads,
  _reads, _contrast, _darkStart 0.20, _readableContrast 4.5,
  _lightnessPrecision 0.001; _derivedDark and _darkLightness removed;
  class and method docs say what a colour outside the eleven paints
  and why the control is the bound
mobile/lib/notes/list/widgets/note_card.dart:     passes the scheme
mobile/lib/notes/editor/note_editor_screen.dart:  passes the scheme
mobile/lib/notes/colour/note_colour_sheet.dart:   passes the scheme
mobile/test/notes/colour/note_palette_contrast_test.dart:
  13 tests: the swatch control test (unchanged claim), the eleven paint
  their table values, the grid's text and control claims, the
  moved-colour claim, as sent in light, 0.20 in dark, blue lifted
mobile/test/notes/editor/note_editor_colour_test.dart:
  _surface builds the scheme _pump gives the brightness
mobile/test/notes/list/note_card_collage_test.dart: passes the scheme
doc/adr/0033-note-colour-is-a-hex-rendered-per-brightness.md: as above
mobile/doc/architecture/editor.md: "The note's colour"
```

## Tests

```yaml
fvm dart format .:   267 files, 0 changed
fvm flutter analyze: No issues found
fvm flutter test:    +2381, All tests passed (base 90cdd41f: +2372;
                     4 tests replaced by 13)
contrast test alone: +13, All tests passed
cairn arch check:    no findings
cairn adr check:     no findings
by hand / device:    none; frames from a widget test only
```

## Documentation

Updated: ADR-0033 (above), `mobile/doc/architecture/editor.md`, the
docs in `note_palette.dart` and the contrast test's file doc. Left
alone: `mobile/doc/slices/colour/colour.md` (says "what a stored hex
paints in each brightness", still true); ADR-0033's "Two maintainer
calls" paragraph, which lists the palette's two calls - the derivation
section now says itself that its rule is a maintainer call.

## Follow-up

None filed. Noticed: the "A" icon's fainter ink on a coloured note is
already `B198`/`T108`.

Tip after the rebase onto b0155835: a5250431 (the same change; suites rerun green by the lead). The frames under artifacts-f345b96d/ show this change.
