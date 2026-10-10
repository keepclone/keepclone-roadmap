# Fill a card's two rows of pictures, whatever their number

# Abstract

A note card shows at most two rows of three pictures, but it puts the
leftover pictures in the first row, so a note with seven pictures shows
four on its card while one with six shows six. Any number above six
that is not a multiple of three loses part of a row, and cards meant to
be the same height are not.

# Context

```yaml
mobile/lib/notes/pictures/attachment_box_plan.dart
  AttachmentBoxGeometry.maxPerRow = 3
  AttachmentBoxPlan.measure: packs every drawable picture, then
    packed.take(maxRows)
  _newestFirst: chunks the record order from the start, reverses each
    chunk, then reverses the chunks - so the short chunk ends up first
mobile/lib/notes/list/widgets/note_card.dart
  NoteCardGeometry.attachmentGridRows = 2 ("three to a row, so six")
mobile/lib/notes/list/layout/note_card_metrics.dart
  attachmentsFor: "which is what makes a card of six pictures and a
  card of sixty the same height"
```

The record holds the pictures oldest first; the collage reads it
backwards. Worked through for seven: the rows become
`[[7], [6,5,4], [3,2,1]]`, `take(2)` keeps `[[7], [6,5,4]]`, and the
card draws four pictures. Any count above six that is not a multiple of
three loses part of a row, and the claim in the metrics comment is false
for those counts. Four and five are drawn whole today.

The editor draws every row of the same packing, and the viewer swipes in
that order (`picturesInCollageOrder`). Neither is bounded, so neither
has the defect.

Decided (open to the maintainer's veto, `30-plan.md`): the card packs
the newest six drawable pictures by the editor's own rule. So up to six
the card is the top of the editor's collage, as today; past six both
rows are full and the oldest pictures are the ones left out. Keep's own
card with seven or more pictures was not checked on a handset for this
preparation.

# Goal

A card draws as many pictures as its bound allows, however many the
note has.

# Acceptance Criteria

- A card draws the newest six of a note's drawable pictures, newest
  first; for four, five, six, seven and sixty pictures it draws four,
  five, six, six and six.
- Only the top row of a card can be partial, and only when the note has
  fewer than six drawable pictures.
- The editor's collage and the viewer's order are unchanged.
- The metrics comment, the plan's own doc and
  `mobile/doc/architecture/pictures.md` say what is true.
- Frames of cards with four, five, six and seven pictures are in the
  task for the maintainer's veto.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F112`'s review — the "six pictures" bound is wrong for a count that
  is not a multiple of three
- `mobile/lib/notes/pictures/attachment_box_plan.dart`:
  `AttachmentBoxPlan.measure`, `_newestFirst`
- `mobile/lib/notes/list/widgets/note_card.dart`:
  `NoteCardGeometry.attachmentGridRows`
- `mobile/lib/notes/list/layout/note_card_metrics.dart`:
  `NoteCardMetrics.attachmentsFor`
