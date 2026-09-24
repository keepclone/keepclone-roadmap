# Draw a picture's placeholder and broken tile on the note's colour

# Abstract

A picture tile whose bytes are not here yet (`_Placeholder`) or will
never draw (`_Broken`) fills itself with the scheme's
`surfaceContainerHighest`. Since `F143` the editor draws a note on its
colour, and the card has done so since `F014`, so on a coloured note
that fill is a grey block cut out of the colour. It should take the
note's control surface, the one rung ADR-0033 leaves a coloured note
for its controls.

# Context

```yaml
today, at 6718c10:
  mobile/lib/notes/pictures/attachment_tile.dart:
    157: _Placeholder -> ColoredBox(colorScheme.surfaceContainerHighest)
    179: _Broken      -> ColoredBox(colours.surfaceContainerHighest),
                         glyph in onSurfaceVariant
  callers of AttachmentTile:
    mobile/lib/notes/pictures/attachment_grid.dart:49   # the editor's grid
    mobile/lib/notes/list/widgets/note_card.dart:383    # the card's collage
  what the editor's controls wear:
    NotePalette.controlSurfaceOf(fill, colours)          # colour/note_palette.dart:130
    note_editor_screen.dart:435 resolves it once per draw and hands it
    down; editor_bottom_bar.dart:336 is `surface ?? surfaceContainerHighest`
  Default (no colour):
    surfaceOf answers null and every role stays the scheme's, so a
    Default note keeps surfaceContainerHighest - unchanged by this task
slices (mobile/doc/slices/):
  pictures.may_depend_on: [core, sync]   # not colour
  colour.may_depend_on:   []
```

The tile is shared by the editor's grid and the card's collage, so
both show the grey block and both are fixed by the same change. The
card resolves its own fill (`note_card.dart:296`, `surfaceOf`); the
editor resolves fill and control surface in `_scaffold`.

`_PlayIcon` on the card (`note_card.dart:453`) wears the same
`surfaceContainerHighest` over the card's colour. It is the same shape
of finding; whether it follows is for preparation to say from a
rendered picture, not a default here.

`B108` (in progress) draws the card's collage to the card's edges and
touches `note_card.dart`'s collage; whichever lands second rebases.

## Open question: how the tile learns the surface

```yaml
A_handed_in:               # default, open to veto
  what:  AttachmentTile (and AttachmentGrid, ReservedAttachmentBoxes)
         take the surface as a parameter, null meaning the scheme's
         surfaceContainerHighest; the editor passes its control
         surface, the card passes controlSurfaceOf(its fill)
  for:   the shape the bottom bar already has (`surface ?? ...`); the
         pictures slice gains no edge and never reads a note's colour
  cost:  a parameter threaded through two widgets on the way down
B_pictures_reads_colour:
  what:  a may_depend_on edge pictures -> colour, and the tile resolves
         the surface from a colour it is handed
  for:   the tile knows the rule itself
  cost:  a new slice edge for one expression; the tile still has to be
         told the note's colour, so nothing is saved
```

# Goal

On a coloured note, a picture tile that is waiting or broken wears the
note's control surface, in the editor and on the card, in light and
dark; on a Default note it is unchanged.

# Acceptance Criteria

- In the editor and on the list's card, a coloured note's placeholder
  and broken tiles fill with `NotePalette.controlSurfaceOf` of the
  note's fill, in both brightnesses; widget tests find the fill and
  were seen red on today's code.
- A Default note's tiles still fill with `surfaceContainerHighest`
  (a guard test).
- The broken glyph stays legible over the new fill (it is
  `onSurfaceVariant` today; preparation checks the contrast
  `controlSurfaceOf`'s doc states for `onSurface`, and says which
  colour the glyph takes).
- `cairn arch check` reports no new mobile finding.
- `mobile/doc/architecture/pictures.md` says what a waiting or broken
  tile wears, and why.
- The mobile gate in `CLAUDE.md` is clean.

# Evidence

- `F143`'s `50-result.md`, Follow-up: "`pictures/attachment_tile.dart:157,179`
  fills the placeholder and the broken tile with
  `surfaceContainerHighest`, which is a grey block on a coloured note."
- `mobile/lib/notes/pictures/attachment_tile.dart:147-196`
- `mobile/lib/notes/colour/note_palette.dart:114-134` (`controlSurfaceOf`)
- `mobile/lib/notes/editor/note_editor_screen.dart:423-436`
- ADR-0033 (the surfaces a coloured note's controls wear)
