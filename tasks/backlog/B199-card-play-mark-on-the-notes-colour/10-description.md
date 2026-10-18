# Draw the card's play mark on the note's colour

# Abstract

A note card holding something to play (a voice memo, any attachment
that is not a picture) shows its play mark as a grey circle whatever
the card's colour, so on a coloured card it is a grey disc set into the
colour. `B110` fixed the same look for the picture tiles; this mark
takes what `B110` landed.

# Context

Found preparing `B110` (its `30-plan.md`, V4 and Boundaries) on
2026-09-27, and visible in `B110-tiles.png` beside B110's files.

```yaml
code, at 90cdd41f:
  mobile/lib/notes/list/widgets/note_card.dart
    313-316  build: the card's fill, NotePalette.surfaceOf
    351-356  build: controlSurfaceOf(fill) for the picture tiles (B110)
    359-363  _TextRows, handed `plays` and nothing about the colour
    500      _LabelStrip: if (plays) const _PlayIcon()
    549-571  _PlayIcon: circle in surfaceContainerHighest,
             play_arrow in onSurfaceVariant, whatever the fill
  mobile/lib/notes/colour/note_palette.dart  controlSurfaceOf
  frontend/lib/notes/presentation/notes_list/widgets/note_card.dart:537
    the old client's _PlayIcon: the same grey circle; nothing to keep
no test reads the play mark's colours today
```

`B110` (done) settled the shape for a mark on a card: on a coloured
note it wears `controlSurfaceOf(fill)`, ADR-0033's one rung, and its
glyph is `onSurface`, the pair the contrast test holds at 4.5:1; on
Default it keeps `surfaceContainerHighest` and `onSurfaceVariant`.

Keep draws nothing on a coloured card in a grey of its own: its marks
on a card (label and reminder chips) are a translucent dark over the
note's colour, so they take a shade of that colour.
`controlSurfaceOf` is the same idea, `onSurface` at 0.07 over the
fill. Keep's own play mark on a coloured card was not compared on a
device here (`30-plan.md`, V8).

Waits for `B197`: both edit `NoteCard.build` and the contrast test's
doc, and `B197` makes `onSurface` on `controlSurfaceOf` hold on an
imported colour too, which the mark then reads (`30-plan.md`, V2).

# Goal

On a coloured card the play mark wears the card's control surface with
an `onSurface` glyph, in light and dark, as `B110`'s tiles do; on a
Default card it is unchanged. Its size, place and name do not change.

# Acceptance Criteria

- On a coloured card, light and dark, the play mark's circle is
  `NotePalette.controlSurfaceOf` of the card's fill and its glyph is
  `onSurface`; on a Default card they are `surfaceContainerHighest` and
  `onSurfaceVariant`. Widget tests find both; the coloured ones were
  seen red on the code before the change.
- The contrast test names the play mark as a reader of the
  `onSurface`-on-`controlSurfaceOf` pair.
- `mobile/doc/architecture/notes-list.md` says what the play mark
  wears and why, and `mobile/doc/slices/colour/colour.md` names it
  beside the tile.
- Frames of a coloured and a Default card with a play mark, light and
  dark, before and after, are in `artifacts-<sha>/` for the veto.
- The mobile gate in `CLAUDE.md` is clean.

# Evidence

- `B110`'s `30-plan.md`, V4 and Boundaries ("Not in scope: `_PlayIcon`
  on the card"), and its `50-result.md`
- `B110-tiles.png` beside B110's files
- `mobile/lib/notes/list/widgets/note_card.dart:500, 549-571`
- `doc/adr/0033-note-colour-is-a-hex-rendered-per-brightness.md`, the
  one rung (lines 201-214)
