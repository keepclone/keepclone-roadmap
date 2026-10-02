# B108 result

## Commit

Committed on `fix/B108-collage-to-the-card-edges` as `929c11a`, on
`092874a`:

```text
fix(notes): draw a card's pictures to its edges, as keep does

The collage sat inside the card's 12 dp padding with an 8 dp gap
under it, while Keep and the editor draw it edge to edge. It is now
packed at the card's own width, flush with its top and sides and
clipped by the rounded corners; the border lies over the picture and
the title sits the card's 12 dp below it, as in the editor.

The height prediction moves with it and adds the rows in the order
the laid-out card does, so it stays exact.

Closes B108
```

## Summary

A card with pictures now draws its collage flush with the card's top and
side edges, packed at the card's width (column less margin), clipped by the
card's rounded corners (`Clip.antiAlias` on the `Card`, D3), with the
hairline or the selection's border lying over the picture (D4, unchanged
`borderOnForeground`). The title, preview and strip keep the full 12 dp
padding, so the title sits 12 dp below the collage, where the editor's does
(D1); `attachmentGridGap` is gone. A card without pictures is unchanged.

`NoteCardMetrics` packs the collage at a new `cardWidth` (`contentWidth`
stays the text's) and sums the rows in the order the laid-out card does.
That order matters: with the collage outside the padding, the old order
landed one ulp off on one matrix case; the prediction is exact again with
no tolerance.

Where to look: `NoteCard.build` and the new private `_TextRows`;
`NoteCardMetrics._heightOf`/`_textHeight`.

## Changes

| File | Now |
|---|---|
| `mobile/lib/notes/list/widgets/note_card.dart` | `Card(clipBehavior: antiAlias) > InkWell > Column[collage, Padding > _TextRows]`; `attachmentGridGap` removed; class docs say where the collage sits |
| `mobile/lib/notes/list/layout/note_card_metrics.dart` | `cardWidth` for the collage; `_heightOf` without the gap, summed box inside box; docs |
| `mobile/lib/notes/editor/note_pictures.dart` | `NoteCollage.gap`'s doc names the card's padding (doc only) |
| `mobile/test/notes/list/note_card_collage_test.dart` | new: the first tile at the surface's top-left and the last tile's right on its right edge (pins D2's width); both top corner pixels are the ground and below them the picture (clip); title 12 dp below the collage and 12 dp in; a card without pictures keeps its title at the padding |
| `mobile/doc/architecture/notes-list.md` | the collage is full-bleed as in the editor and Keep; a trap, bound to the metric and the card, on why the metric sums in the card's own order |
| `mobile/doc/architecture/pictures.md` | "The collage": both surfaces draw it edge to edge |

`note_card_metrics_test.dart` untouched: the matrix already held one,
three and six pictures at both widths and three scales.

## Tests

- Red before green for each new claim and for the matrix (66 red at the
  widget change, all eleven picture cases); quoted in `40-log.md`.
- Gate: format exit 0; analyze clean; `fvm flutter test` +1390 all
  passed (+1399 on `092874a`); metrics test alone +249; `attachmentGridGap` grep empty;
  `clipBehavior` one line; nothing under `frontend core backend
  mobile/lib/core`.
- `note_card_hairline_test.dart` passes untouched.
- Mutation check: packing the collage at `contentWidth` again turns the
  edge and clip tests red.
- No device run here (no emulator); the emulator on 2026-09-24, see
  Device check.

## Frames, and what the corners show

`{keepclone}/screenshots/B108-8b372fb` — `light.png`,
`dark.png` (the real list, mixed cards, one selected with pictures, real
JPEG bytes), `*-corners.png` magnified corners, the scratch test beside
them, and `savelayer-comparison/`.

**D3's risk shows.** At 2x there is a one-pixel ring of the picture's
colour outside the border along the rounded corner: blue outside the
hairline of an uncoloured card, pink outside the selected card's 2 dp
border, in light and dark. It shows under magnification; at 1:1 I could
not pick it out. `Clip.antiAliasWithSaveLayer` only makes it a little
paler. The coloured cards with no border show a plain antialiased edge.
The maintainer judges it from the picture; a veto is a follow-up.

## Documentation

`notes-list.md` and `pictures.md` updated as above. The sum order is a
trap in `notes-list.md` ("The prediction has to add the rows in the
card's own order"), which `cairn context` hands out on
`note_card_metrics.dart` and `note_card.dart`, and a doc comment on
`_heightOf`.

## Follow-up

- If the corner fringe is vetoed: painting the border outside the clip
  (e.g. the card's border drawn by a wrapper over a clipped child), or
  clipping a pixel inside the stroke. Either is a change to T073's card
  shape, so it is a task, not a tweak.

## Device check

```yaml
date:    2026-09-24
by:      the lead's agent
build:   a debug build of main at e6a87a6, APK sha256
         1db3685b2b597c9f6f9ea8ba6c74050a45f133bfbd6bae0cb724d5acd3171cc8
device:  emulator-5554
frames:  {keepclone}/screenshots/checks-e6a87a6
```

- **A mixed list: PASS.** A card's collage is flush with its top and
  sides. Frame: `B108-list-collage.png`.
