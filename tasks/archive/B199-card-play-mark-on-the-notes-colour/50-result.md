# Result — B199

Branch `fix/B199-play-mark-on-the-notes-colour`, tip `11fddb4e`, cut
from `a5250431` (main with B197). Committed on the branch under the
lead's permission; not pushed. Under the lead's brief, the status
changes (`roady task start` / `review`) are the lead's and were not run
here.

## Commit

```text
fix(notes): draw the card's play mark on the note's colour

On a coloured card the play mark was a grey circle of the scheme's own,
a disc set into the colour. It now wears the card's control surface
with an onSurface glyph, as a picture tile not drawn yet beside it
does (B110), and the card resolves that surface once for both. Default
keeps the grey pair; size, place and name do not change.

Closes B199
```

## Summary

`NoteCard.build` resolves the control surface once (null on Default)
and hands the one value to `ReservedAttachmentBoxes` and, through
`_TextRows` and `_LabelStrip`, to `_PlayIcon` (V4). `_PlayIcon` paints
its circle in that surface, or `surfaceContainerHighest` on null, and
its glyph `onSurface` on a surface, `onSurfaceVariant` on null:
`AttachmentTile`'s rule. Size, place, glyph and `semanticLabel` are
unchanged. Nothing a note stores changes.

## Acceptance Criteria

**1. Coloured: control surface and `onSurface`; Default: the grey
pair; red before the change.** New group "the play mark stands on the
card" in `note_card_collage_test.dart`, each claim in light and dark
(6 tests):

```yaml
coloured card, wears the control step with an onSurface glyph:  green
Default card, keeps the scheme's grey pair:                      green
coloured card, wears what a picture not drawn yet beside it wears: green
on a5250431's card code (tests added, card unchanged):
  4 red - both coloured claims, light and dark
    light expected circle 0.9203/0.6456/0.6179, actual 0.9216/0.8824/0.8314
    dark  expected circle 0.4985/0.1456/0.2260, actual 0.2235/0.2039/0.1686
  2 green - the Default claims, which hold the unchanged behaviour
```

Mutations (each on `note_card.dart`, the collage test run, reverted):

| # | Mutation | Result |
|---|---|---|
| 1 | glyph always `onSurfaceVariant` | red: coloured "control step with an onSurface glyph", light and dark |
| 2 | glyph always `onSurface` | red: Default "grey pair", light and dark |
| 3 | `_TextRows` handed `fill` instead of the control surface | red: coloured "control step" and "wears what a picture … wears", light and dark (4) |
| 4 | `ReservedAttachmentBoxes` handed `fill`, the mark keeps the control surface | red: "wears what a picture … wears" light and dark, B110's two tile tests, and the corner-clip test (5) |

Outputs: the executor's scratchpad, `B199-collage-red.txt`,
`B199-mutation-1.txt` to `-4.txt`.

**2. The contrast test names the play mark.** The swatch test is now
"in light/dark, an icon on a control, a broken picture's glyph and a
card's play mark over every swatch clear 4.5:1", and the file doc names
the play mark as a reader of `onSurface` on `controlSurfaceOf`. No loop
added (+13 tests in that file, as before). Without the change neither
names it: `git show a5250431:mobile/test/notes/colour/note_palette_contrast_test.dart`
has no "play".

**3. Docs.** `mobile/doc/architecture/notes-list.md` has a new section,
"The play mark wears the note's colour", after "A kept copy's chip
leads the label strip": what it wears on Default and on a colour, why
(Keep's card marks are a shade of the note's colour; ADR-0033's one
rung; the pair the contrast test holds), the one resolution, and that
it is paint only. `mobile/doc/slices/colour/colour.md` lines 3-4 now
read "a control — or a picture not drawn yet, or a card's play mark —".

**4. Frames.** See below.

**5. Mobile gate clean.** See Tests.

## Frames

Directory:
`{keepclone}/roadmap/tasks/B199-card-play-mark-on-the-notes-colour/artifacts-11fddb4e`

From a throwaway widget test over the real `NoteCard`, `AppTheme.light`
and `AppTheme.dark`, Roboto and Material Icons from the pinned SDK,
pixel ratio 3; not a device. Each row is a card holding a voice memo
and two labels, on Coral, Fog and Default. Start with the compare
frames, before (left) beside after (right):

```text
.../artifacts-11fddb4e/card-play-light-compare.png
.../artifacts-11fddb4e/card-play-dark-compare.png
```

The single frames are beside them as
`card-play-<light|dark>-<before|after>.png`, each with a `.txt` caption
giving each mark's circle, glyph and ratio:

| | before (all three) | after Coral | after Fog | after Default |
|---|---|---|---|---|
| light | `#EBE1D4` / `#4D4639`, 7.22:1 | `#EBA59E` / `#1F1B13`, 8.47:1 | `#C7D6DE` / `#1F1B13`, 11.52:1 | unchanged, 7.22:1 |
| dark | `#39342B` / `#D0C5B4`, 7.25:1 | `#7F253A` / `#EBE1D4`, 7.29:1 | `#336C7E` / `#EBE1D4`, 4.54:1 | unchanged, 7.25:1 |

What they show: on a colour, the mark is now a slightly deeper (light)
or lighter (dark) shade of the card instead of a beige or dark grey
disc. Default is pixel-for-pixel the same. One to weigh: on Fog in dark
the glyph is 4.54:1, the pair's lowest, as the plan's Risks said; it
clears 4.5:1. A device frame, and Keep's own play mark beside it, are
owed to the next device batch (V7, V8).

## Changes

```yaml
mobile/lib/notes/list/widgets/note_card.dart:
  build resolves the control surface once and hands it to the tiles
  and to _TextRows; _TextRows and _LabelStrip pass `Color? surface`
  on; _PlayIcon takes it, picks circle and glyph by it; doc comments
  say why (the one rung, the tile beside it, the contrast pair)
mobile/test/notes/list/note_card_collage_test.dart:
  group "the play mark stands on the card" (6 tests), _playMark,
  _card takes `plays` (a voice memo after the pictures), file doc
mobile/test/notes/colour/note_palette_contrast_test.dart:
  the swatch test's name and the file doc name the play mark
mobile/doc/architecture/notes-list.md:  new section, as above
mobile/doc/slices/colour/colour.md:     lines 3-4, as above
```

Untouched, per the Boundaries: `note_card_metrics.dart`,
`note_palette.dart`, the `surfaceOf` line, ADR-0033, `editor.md`,
`_CopyChip`, `_LabelChip`, the strip's `canvasColor`, `AttachmentTile`,
B198's `_Pill`/`_Circle`, T108's readers, `frontend/`, `core/`.

## Tests

```yaml
fvm dart format .:   267 files, 0 changed
fvm flutter analyze: No issues found
fvm flutter test:    +2387, All tests passed (base a5250431: +2381;
                     6 new tests; the metrics matrix, which holds every
                     card's height, unchanged and green)
collage test alone:  +17, All tests passed
cairn arch check:    no findings
by hand / device:    none; frames from a widget test only
```

## Documentation

Updated: `notes-list.md`, `slices/colour/colour.md`, the docs in
`note_card.dart`, the contrast and collage tests' file docs. Left
alone: `editor.md` (the editor screen's colour table, V6), ADR-0033 (the
mark sits inside its one-rung rule).

## Follow-up

None filed. The contrast test's swatch test name is also renamed by
B198 (in review); whichever lands second keeps both readers in the
name.

Tip after the rebase onto 24386b0e: 08e5928e (the same change; the two contrast-test text conflicts with B198 resolved keeping both readers; suites rerun green by the lead). The frames under artifacts-11fddb4e/ show this change.
