# Plan — B199

Prepared under the v2.1 lead on 2026-10-18 against `90cdd41f`. Every
open question is closed by a default below. No row is a signal: nothing
a note stores changes, ADR-0033's one-rung rule is followed and not
edited, and the shape is the one `B110` landed and the maintainer
accepted.

## Open to veto

| # | Default taken | Why | The other choice |
|---|---|---|---|
| V1 | On a coloured card the circle is `controlSurfaceOf(fill)` and the glyph `onSurface`; Default keeps `surfaceContainerHighest` and `onSurfaceVariant` | The shape `B110` landed for the tiles on the same card; ADR-0033's one rung; the pair the contrast test holds | No fill on a coloured card, the glyph alone in `onSurface`, as label chips are unfilled; or leave the grey |
| V2 | `depends_on: B197` | Both edit `NoteCard.build` (B197 lines 313-316, this task the lines below), the contrast test's file doc and the collage test's `surfaceOf` calls; after B197 the mark's pair also holds on an imported colour, where today it is about 4.1:1 on a dark yellow | Run beside B197 and rebase the three files |
| V3 | No dependency on `B198` | B198 edits the editor's `_Pill` and `_Circle`, not the card; the only shared line is the contrast test's name, which the second to land merges | Wait for B198 |
| V4 | `NoteCard.build` resolves the control surface once and hands it, null on Default, through `_TextRows` and `_LabelStrip` to `_PlayIcon`, as it already hands it to `ReservedAttachmentBoxes` | One resolution per card, so the tiles and the mark cannot disagree; the leaf widget stays free of `NotePalette` | `_PlayIcon` resolves `card.colour` itself; or a scoped `Theme` (`editor.md` rejects one for the editor) |
| V5 | The new widget tests go in `test/notes/list/note_card_collage_test.dart`, as a group beside B110's tile group | Its pump already takes a colour and a brightness, and B110's tile claims, the same pair, live there | A new test file with a pump of its own |
| V6 | Docs: a short section in `mobile/doc/architecture/notes-list.md` beside "A kept copy's chip leads the label strip", and one phrase in `mobile/doc/slices/colour/colour.md` line 3; `editor.md` is not touched | The mark is on the card, which `notes-list.md` owns; `editor.md`'s colour table is the editor screen's, and B197 edits it | A row in `editor.md`'s "The note's colour" table |
| V7 | Frames from a throwaway widget test over the real `NoteCard` (as B110's), into `artifacts-<sha>/`; a device frame is owed to the next device batch | The shape is settled; the frames confirm the real widget draws it; no emulator is held for this task | Device screencaps, waiting for an emulator |
| V8 | Keep's own play mark on a coloured card is not compared on a device; the default rests on Keep's card chips being a translucent shade of the note's colour | No device is held; the device batch that takes V7's frame compares | Wait for a Keep device frame before execution |

## Analysis

```yaml
at 90cdd41f:
  mobile/lib/notes/list/widgets/note_card.dart
    NoteCard.build 311-371:
      fill = NotePalette.surfaceOf(card.colour, brightness)   313-316
      ReservedAttachmentBoxes(surface: fill == null ? null
        : controlSurfaceOf(fill, scheme))                      351-356
      _TextRows(card, preview, plays)                          359-363
    _TextRows 376-412 -> _LabelStrip(labels, plays, copyNotice)
    _LabelStrip 473-507: Theme(canvasColor: transparent), Wrap:
      _CopyChip?, if (plays) const _PlayIcon(), label chips
    _PlayIcon 549-571: SizedBox.square(playIconSize), circle in
      surfaceContainerHighest, Icon(play_arrow, playIconSize / 2,
      onSurfaceVariant, semanticLabel)
  mobile/lib/notes/list/layout/note_card_metrics.dart
    predicts the mark's box from playIconSize only; no colour
  mobile/lib/notes/pictures/attachment_tile.dart
    B110's pattern: `Color? surface`, glyph onSurface on a handed
    surface, onSurfaceVariant on null
  tests:
    note_card_collage_test.dart  B110's tile group (109-144), _pump
                                 with colour and brightness; its
                                 _card builds pictures only
    note_card_metrics_test.dart  cards with something to play (98,
                                 304-357): heights, never colours
    note_palette_contrast_test.dart:46-52, 65-66  the pair's readers
  frontend/: the same grey _PlayIcon (537-559); nothing to keep
after B197 lands (V2):
  surfaceOf takes the ColorScheme; the line numbers above move
```

## Implementation Strategy

- In `NoteCard.build`, resolve the control surface once, null when
  `fill` is null, and hand the same value to `ReservedAttachmentBoxes`
  and to `_TextRows` (V4).
- `_TextRows` and `_LabelStrip` take `Color? surface` and pass it on;
  `_PlayIcon` takes it. Its circle is the surface, or
  `surfaceContainerHighest` on null; its glyph is `onSurface` on a
  surface, `onSurfaceVariant` on null — `AttachmentTile`'s rule.
- Doc comments say why: the one rung, the tile beside it, the pair the
  contrast test holds.

Rejected on the way: `_PlayIcon` resolving the colour itself, a scoped
`Theme` (V4); no fill on a coloured card (V1); a second `surfaceOf`
call in the card.

## Files to Modify

```yaml
mobile/lib/notes/list/widgets/note_card.dart:
  build (one resolution of the control surface), _TextRows,
  _LabelStrip and _PlayIcon take the surface; doc comments
mobile/test/notes/list/note_card_collage_test.dart:
  a group for the play mark (V5); a way to build a card that holds
  something to play
mobile/test/notes/colour/note_palette_contrast_test.dart:
  the swatch test's name and the file doc name the play mark as a
  reader; no new loop
mobile/doc/architecture/notes-list.md:   a short section (V6)
mobile/doc/slices/colour/colour.md:      line 3 names the play mark
```

## Task Checklist

1. Check the assumptions below against the tree; a broken one is a
   line in `40-log.md`.
2. Draw the "before" frames at the base (V7): a card with a play mark
   and two labels, Coral, Fog and Default, `AppTheme.light` and
   `AppTheme.dark`, real Roboto and Material Icons.
3. Write the tests first and see the coloured ones red on today's
   code. Each claim, in light and dark:
   - on a coloured card, the play mark's circle is
     `controlSurfaceOf` of the card's fill and its glyph `onSurface`
   - on a Default card, they are `surfaceContainerHighest` and
     `onSurfaceVariant`
   - on a coloured card that also holds a picture not drawn yet, the
     mark and the waiting tile wear the same colour
4. Change `note_card.dart`.
5. Rename the contrast test's swatch test and its file doc (no new
   loop); write the two docs (V6).
6. Draw the "after" frames, same set, into the same
   `artifacts-<sha>/`; name each in `50-result.md` with what it shows.
7. Run the Definition of done.

## Boundaries

- **No change but the play mark's two colours.** Its size
  (`NoteCardGeometry.playIconSize`), place in the strip, glyph and
  `semanticLabel` stay; nothing in `note_card_metrics.dart` changes,
  and no card's height moves.
- **`B197`'s lines stay `B197`'s**: the `surfaceOf` call in
  `NoteCard.build`, `note_palette.dart`, `editor.md` and ADR-0033 are
  not edited here. ADR-0033 is not edited at all; the mark sits inside
  its one-rung rule.
- **`B198`'s widgets are not touched**: `_Pill`
  (`note_editor_screen.dart`) and `_Circle` (`editor_bottom_bar.dart`).
  T108's `onSurfaceVariant` readers (`checked_section.dart`,
  `checklist_row.dart`, `dragging_row.dart`) neither.
- **The other strip entries stay as they are**: `_CopyChip` keeps
  `secondaryContainer`, `_LabelChip` its outline, `_LabelStrip` its
  transparent `canvasColor`.
- **`AttachmentTile` and `ReservedAttachmentBoxes` keep their
  behaviour**; only the value handed to the latter is now a local of
  `build`.
- **`NotePalette` is not changed**, and the `list` slice gains no edge
  (it already reaches `note_palette.dart`).
- **The contrast test gains no loop**; only its name and file doc move.
- **`frontend/` and `core/` are not touched. No new dependency.**

## Definition of done

Product checks, from `doc/toolbox.md` and `mobile/CLAUDE.md`:

```bash
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
cairn arch check
```

Assumptions about the tree, to check before the first edit, on top of
`B197`'s landing:

- `_PlayIcon` is built only in `_LabelStrip`, and `_LabelStrip` only
  in `_TextRows`, and `_TextRows` only in `NoteCard.build`.
- No test reads the play mark's colours.
- `NoteCard.build` resolves `controlSurfaceOf` once, for
  `ReservedAttachmentBoxes`.
- `notes-list.md` says nothing about a colour on the play mark, and
  `slices/colour/colour.md` line 3 names the control and the picture
  tile as the rung's only takers.

## Risks

- **The mark and the tile on one card disagree**, if they resolve the
  surface twice from different inputs. The same-colour claim in step 3
  shows it.
- **A card's height moves**, if the mark's widget tree changes shape.
  The metrics matrix in `note_card_metrics_test.dart` shows it.
- **The glyph reads faint on Fog in dark**, the pair's lowest swatch
  (about 4.5:1). The contrast test holds the pair; the frames show it.
- **B198 lands first and renames the same contrast test.** The merge
  keeps both readers in the name.

## Noticed

- `_CopyChip` fills with `secondaryContainer` whatever the card's
  colour; its fill is deliberate (what tells it from a label), so it is
  not this task's.
