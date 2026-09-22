# Draw a card's pictures to the bound, whatever the count

# Abstract

The collage chunks by three and puts the remainder first, so a card of
seven pictures draws four where a card of six draws six — the two-row
bound meant to make every card the same height makes it depend on the
count.

# Context

```yaml
mobile/lib/notes/list/widgets/note_card.dart:50
  attachmentGridRows = 2
mobile/lib/notes/list/layout/attachment_box_plan.dart:13
  maxPerRow = 3
mobile/lib/notes/list/layout/attachment_box_plan.dart:148-156
  _newestFirst chunks from the start, reverses each chunk, then
  reverses the chunks - so the remainder chunk ends up first
mobile/lib/notes/list/layout/attachment_box_plan.dart:108
  for (final row in packed.take(maxRows))
mobile/lib/notes/list/layout/note_card_metrics.dart:220-221
  "which is what makes a card of six pictures and a card of sixty the
  same height"
```

Worked through for seven: the chunks become `[[6], [5,4,3], [2,1,0]]`,
`take(2)` keeps `[[6], [5,4,3]]`, and the card draws four pictures. Any
count that is not a multiple of three loses a row's worth, and the
claim in the metrics comment is false for most counts.

# Goal

A card draws as many pictures as its bound allows, however many the
note has.

# Acceptance Criteria

- The two kept rows are full whenever the note has enough pictures, and
  the newest-first order is preserved.
- What a partial row does — and where it sits — is decided by looking
  at the card, against Keep's own collage.
- A test covers four, five, six, seven and sixty pictures and asserts
  how many are drawn.
- The metrics comment says what is true.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F112`'s review — the "six pictures" bound is wrong for a count that
  is not a multiple of three
- `mobile/lib/notes/list/layout/attachment_box_plan.dart:13`, `:108`,
  `:148-156`
- `mobile/lib/notes/list/widgets/note_card.dart:50`
- `mobile/lib/notes/list/layout/note_card_metrics.dart:220-221`
