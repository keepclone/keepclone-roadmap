# Draw the card's play mark on the note's colour

# Abstract

A card whose note holds something to play shows a play mark
(`_PlayIcon`): a circle filled with the scheme's
`surfaceContainerHighest` and an `onSurfaceVariant` icon. It ignores
the card's colour, so on a coloured card it is a grey disc cut out of
the colour — the same defect `B110` fixes for the picture tiles, in
the list slice rather than the pictures slice.

# Context

Found preparing `B110` (its `30-plan.md`, decision V4 and
Boundaries), on 2026-09-27; `B110` leaves it out because it is not a
picture tile, and it shows in `B110-tiles.png`.

```yaml
code, at 44dc3fab:
  mobile/lib/notes/list/widgets/note_card.dart:461   if (plays) const _PlayIcon()
  mobile/lib/notes/list/widgets/note_card.dart:475-493 _PlayIcon
    DecoratedBox(circle, colorScheme.surfaceContainerHighest)
    Icon(play_arrow, colorScheme.onSurfaceVariant)
  mobile/lib/notes/list/widgets/note_card.dart:299   the card's fill
  mobile/lib/notes/colour/note_palette.dart:130      controlSurfaceOf
```

`B110` settles the shape (open to the maintainer's veto on its
frames): on a coloured note a mark on the note wears
`controlSurfaceOf(fill)` and its glyph is `onSurface`; on Default it
keeps `surfaceContainerHighest` and `onSurfaceVariant`. The play mark
follows whatever `B110` lands, which is why it waits for it — and both
edit `note_card.dart`, so landing after it avoids the rebase. If the
maintainer prefers, this folds into `B110` instead (its V4).

# Goal

On a coloured card the play mark wears the card's control surface
with an `onSurface` glyph, in light and dark, as `B110`'s tiles do; on
a Default card it is unchanged.

# Acceptance Criteria

- `_PlayIcon` on a coloured card fills with
  `NotePalette.controlSurfaceOf` of the card's fill and draws its icon
  in `onSurface`; on Default, `surfaceContainerHighest` and
  `onSurfaceVariant`. Widget tests find both and were seen red on
  today's code.
- The colour contrast test names the play mark as a reader of the
  `onSurface`-on-`controlSurfaceOf` pair.
- `mobile/doc/architecture/notes-list.md` says what the play mark
  wears, beside what `B110` writes for the tiles.
- Frames of a coloured card with a play mark, light and dark, are in
  `screenshots/` for the veto.
- The mobile gate in `CLAUDE.md` is clean.

# Evidence

- `B110`'s `30-plan.md`, V4 and Boundaries ("Not in scope: `_PlayIcon`
  on the card")
- `B110-tiles.png` beside B110's files
- `mobile/lib/notes/list/widgets/note_card.dart:461, 475-493`
