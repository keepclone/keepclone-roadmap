# Draw a picture's placeholder and broken tile on the note's colour

# Abstract

A picture tile whose bytes are not here yet (`_Placeholder`) or will
never draw (`_Broken`) fills itself with the scheme's
`surfaceContainerHighest`. Since `F143` the editor draws a note on its
colour, and the card has done so since `F014`, so on a coloured note
that fill is a grey block cut out of the colour. It should take the
note's control surface, the one rung ADR-0033 leaves a coloured note,
as Keep draws a loading tile in a shade of the note's own colour.

# Context

```yaml
today, at 44dc3fab:
  mobile/lib/notes/pictures/attachment_tile.dart:
    157: _Placeholder -> ColoredBox(colorScheme.surfaceContainerHighest)
    181: _Broken      -> ColoredBox(colours.surfaceContainerHighest),
    192:                 glyph in onSurfaceVariant
  the path down to the tile:
    editor: note_editor_screen.dart _scaffold (535-540, fill and
            control) -> _note (578) -> NoteCollage (note_pictures.dart:26)
            -> AttachmentGrid (attachment_grid.dart:14) -> AttachmentTile
    card:   note_card.dart build (299, fill) -> ReservedAttachmentBoxes
            (398) -> AttachmentTile (416)
  what the editor's controls wear:
    NotePalette.controlSurfaceOf(fill, colours)   # note_palette.dart:130
    editor_bottom_bar.dart:342 and note_editor_screen.dart:1024 are
    `surface ?? surfaceContainerHighest`
  Default (no colour):
    surfaceOf answers null and every role stays the scheme's, so a
    Default note keeps surfaceContainerHighest - unchanged by this task
slices (mobile/doc/slices/):
  pictures.may_depend_on: [core]         # not colour
  list, editor may reach colour/note_palette.dart
  colour.may_depend_on:   []
```

The tile is shared by the editor's grid and the card's collage, so
both show the grey block and both are fixed by the same change.

## How the tile learns the surface (default taken, open to veto)

```yaml
A_handed_in:               # taken
  what:  AttachmentTile, AttachmentGrid, NoteCollage and
         ReservedAttachmentBoxes take the surface as a parameter, null
         meaning the scheme's surfaceContainerHighest; the editor passes
         the control surface it already resolves, the card passes
         controlSurfaceOf(its fill)
  for:   the shape the bars already have (`surface ?? ...`); the
         pictures slice gains no edge and never reads a note's colour
  cost:  a parameter threaded through the widgets on the way down
B_pictures_reads_colour:   # rejected
  what:  a may_depend_on edge pictures -> colour, and the tile resolves
         the surface from a colour it is handed
  cost:  a new slice edge for one expression; the tile still has to be
         told the note's colour, so nothing is saved
```

## The glyph (default taken, open to veto)

On a coloured note the broken glyph is `onSurface`, the pair
`controlSurfaceOf` is sized for and the colour test already holds at
4.5:1 for all eleven swatches in both brightnesses. `onSurfaceVariant`
over the same fill falls to about 3.4:1 (Fog, dark). On Default it
stays `onSurfaceVariant`.

# Goal

On a coloured note, a picture tile that is waiting or broken wears the
note's control surface, in the editor and on the card, in light and
dark; on a Default note it is unchanged.

# Acceptance Criteria

- In the editor and on the list's card, a coloured note's placeholder
  and broken tiles fill with `NotePalette.controlSurfaceOf` of the
  note's fill, in both brightnesses; widget tests find the fill and
  were seen red on today's code.
- On a coloured note the broken glyph is `onSurface`; on Default it
  stays `onSurfaceVariant`. The colour contrast test names the glyph as
  a reader of the `onSurface`-on-`controlSurfaceOf` pair it pins.
- A Default note's tiles still fill with `surfaceContainerHighest`
  (a guard test).
- Nothing under `mobile/lib/notes/pictures/` imports the colour slice;
  `cairn arch check` reports no new mobile finding.
- `mobile/doc/architecture/pictures.md` says what a waiting or broken
  tile wears, and why; the editor page's colour table has the row.
- Frames of a coloured note with a waiting and a broken tile, light and
  dark, from the device, are in the screenshots folder for the veto.
- The mobile gate in `CLAUDE.md` is clean.

# Evidence

- `F143`'s `50-result.md`, Follow-up: "`pictures/attachment_tile.dart:157,179`
  fills the placeholder and the broken tile with
  `surfaceContainerHighest`, which is a grey block on a coloured note."
- `mobile/lib/notes/pictures/attachment_tile.dart:144-200`
- `mobile/lib/notes/colour/note_palette.dart:114-134` (`controlSurfaceOf`)
- `mobile/lib/notes/editor/note_editor_screen.dart:529-540`
- ADR-0033 (the one rung over a coloured note)
- `frontend/lib/notes/presentation/attachments/attachment_tile.dart:160,183`:
  the old client drew the same grey, so there is no look of its to keep
- `B110-tiles.png` beside this file: today and B110 on all eleven and
  Default, light and dark (a drawing of the rule, not a device frame)
