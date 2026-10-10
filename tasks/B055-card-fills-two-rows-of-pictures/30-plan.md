# B055 plan: fill a card's two rows of pictures

## Open to veto

| # | Default taken | Rejected alternative |
| --- | --- | --- |
| 1 | The card packs the **newest six** drawable pictures by the editor's rule. Up to six, the card is the top of the editor's collage, as today; past six, both rows are full and the oldest pictures are left out. Seven draw `[[7,6,5],[4,3,2]]` | Keep the editor's first two rows (today's `[[7],[6,5,4]]`): matches the editor's top exactly, but a card of seven shows four pictures and is taller than a card of six |
| 2 | Past six, the card and the editor's top differ: the editor shows `[7]` alone above `[6,5,4]` | Make the editor fill its top row too (partial row at the bottom): changes Keep's "a full row pushes a new one in above it", which the editor and the viewer order are built on |
| 3 | The bound is applied inside `AttachmentBoxPlan.measure`, after the undrawable pictures are dropped: `maxRows` now means "pack the newest `maxRows × maxPerRow` drawable pictures" | Trim `card.attachments` in `NoteCardMetrics.attachmentsFor`: a newest picture with no usable shape would then cost the card a box; and a second parameter (`maxPictures`) beside `maxRows`: two numbers for one bound |
| 4 | Nothing on the card says pictures were left out, as today (`NoteCardGeometry.attachmentGridRows` records "no +n" as Keep's answer) | A "+n" mark on the last box |
| 5 | Keep's card with seven or more pictures is not checked on a handset in this task; the frames go to the maintainer, who may compare them with Keep (optional step, below). A veto from a frame becomes a follow-up task | Block the task on a handset check of Keep: no device with Keep is in the loop for an agent |
| 6 | Scores: `ease` 7 → 8 (ICE 288), `ai_confidence` 3 → 4; `impact`, `confidence`, `evidence_confidence`, `consistency` stay | — |

## Analysis

Symbols, not lines.

- `AttachmentBoxPlan.measure` (`mobile/lib/notes/pictures/
  attachment_box_plan.dart`) drops entries with no usable shape
  (`_aspectOf` null), packs the rest with `_newestFirst`, then keeps
  `packed.take(maxRows)`.
- `_newestFirst` chunks the record order (oldest first) into threes
  from the start, reverses each chunk and the list of chunks. The short
  chunk, holding the newest pictures, comes out on top. With a bound of
  two rows, any count above six that is not a multiple of three keeps a
  short top row and drops part of what could be drawn.
- Three callers. `NoteCardMetrics.attachmentsFor` passes
  `maxRows: NoteCardGeometry.attachmentGridRows` (2). The editor's
  `note_pictures.dart` and `picturesInCollageOrder` in
  `attachment_grid.dart` pass `maxRows: attachments.length`, which is
  never a bound.
- The card draws the plan it is handed and measures nothing (ADR-0031,
  "Part of a card is described twice"; `notes-list.md`). So the height
  prediction follows the change with no edit; the metrics matrix in
  `test/notes/list/note_card_metrics_test.dart` holds prediction and
  laid-out height equal.
- The card's collage is inert: no tap, no viewer. Only the editor opens
  the viewer, so the viewer's order is the unbounded packing.

## Implementation strategy

1. In `AttachmentBoxPlan.measure`, after the drawable list is built,
   keep only its last `maxRows × AttachmentBoxGeometry.maxPerRow`
   entries (the newest), then pack them with `_newestFirst` unchanged.
   The kept list can never pack past `maxRows` rows, so the `take`
   has nothing left to do; drop it or keep it, whichever reads simpler.
2. Rewrite the docs that state the bound: `measure`'s doc ("taking at
   most `maxRows` of the packed rows"), the comment on
   `NoteCardMetrics.attachmentsFor`, and `pictures.md` "The collage"
   ("The card takes two rows … and says nothing about the rest").
   Each says: the card packs the newest six by the same rule, so only
   its top row can be short, and only under six pictures.
3. Tests (claims below), then the frames.

## Files to modify

| File | Why |
| --- | --- |
| `mobile/lib/notes/pictures/attachment_box_plan.dart` | The bound keeps the newest pictures, not the newest rows; `measure`'s doc |
| `mobile/lib/notes/list/layout/note_card_metrics.dart` | The `attachmentsFor` comment only |
| `mobile/doc/architecture/pictures.md` | "The collage": what the card takes |
| `mobile/test/notes/pictures/attachment_grid_test.dart` | Packing claims, beside the existing ones |
| `mobile/test/notes/list/note_card_collage_test.dart` | Card claims, through the real card |
| `mobile/test/notes/list/note_card_metrics_test.dart` | Rename the "a seventh, drawn nowhere" case if its name stops being true; add a case only if a claim is not already held |

## Task checklist

1. Check the assumptions below against the tree.
2. Write the tests for the claims; see them fail where the claim is new.
3. Change `measure`.
4. The three doc texts of strategy step 2.
5. Render the frames; write their path in `40-log.md`.
6. The done gate.

### Claims the tests must prove

- A card with four, five, six, seven and sixty pictures draws four,
  five, six, six and six tiles.
- The tiles a card draws are the newest pictures, newest first, in the
  rows the default gives (row 1 of the veto table).
- Only a card's top row is ever short, and only under six pictures.
- A newest picture with no usable shape does not cost the card a box:
  seven pictures, the newest unusable, draw six.
- The editor's collage of seven is still `[[7],[6,5,4],[3,2,1]]`, and
  the viewer's order is unchanged.
- The card's predicted height still equals its laid-out height for a
  count above six (the metrics matrix).

### Frames for the maintainer

A throwaway widget test renders the real list at a two-column phone
width, light theme: cards with four, five, six and seven pictures, and
beside them the editor's collage for the same seven. Each picture is
real bytes and visibly numbered or coloured by its age, so the order can
be read from the frame.

```yaml
out:   the task directory, artifacts-<sha>/  # sha: the commit drawn
       # from, short
files: one PNG per surface or one combined frame, and the scratch test
       beside them, prefixed B055-
never: a golden file, a font or the scratch test under mobile/
```

### Optional, on a phone (the maintainer's)

On a handset with Google Keep: a note with seven pictures added one by
one, its card in the list beside the frame of the seven-picture card.
Not part of done.

## Boundaries

- **The editor's collage and the viewer's order do not change.**
  `note_pictures.dart`, `attachment_grid.dart` (`AttachmentGrid`,
  `picturesInCollageOrder`) and `_newestFirst` stay as they are.
- **`note_card.dart` is not edited.** `NoteCardGeometry.attachmentGridRows`
  and its comment ("three to a row, so six") become true and stay. The
  card widget, its title and its preview bound are `B056`'s.
- **In `note_card_metrics.dart`, only the `attachmentsFor` comment.**
  `_titleHeight` and the title's measurement are `B056`'s. Both tasks
  may add cases to the metrics test matrix; whichever lands second
  rebases.
- **No "+n" or any mark for left-out pictures** (veto row 4).
- **`_rowOf` and `_stacked` are not touched**: their sums are asserted
  exactly against the laid-out card (`notes-list.md`, "The prediction
  has to add the rows in the card's own order").
- `frontend/` is a frozen reference (`F117`); not edited.
- No core change: the card already carries the pictures' shapes
  (ADR-0034).

## Definition of done

Product checks:

```bash
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
```

Assumptions about the tree, to check before the first edit:

- `AttachmentBoxPlan.measure` has three callers: `attachmentsFor`
  bounded at `NoteCardGeometry.attachmentGridRows`, and two passing
  `attachments.length`.
- The record holds pictures oldest first; `_newestFirst` reads it
  backwards (its doc's worked example).
- No test asserts that a card of seven draws four tiles. If one does, it
  pins the old default and changes with this task.
- No in-flight task (`B053`, `B054`, `F154`) edits these files.

## Risks

- **A card of seven or more is now a different height.** Any test that
  pinned an absolute card height for more than six pictures moves. The
  metrics matrix compares prediction to layout, so it does not.
- **Keep may do what the code does today** (row 1's rejected
  alternative). The frames and the optional phone step are where that
  shows; a veto is a follow-up task restoring `take(maxRows)` semantics.
