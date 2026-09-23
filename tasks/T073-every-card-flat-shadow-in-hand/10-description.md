# Draw every note card flat, and give only the card in hand a shadow

# Abstract

Every note card in the list is drawn flat, with no shadow, whether it
has a colour or not, in light and in dark. The only card with a shadow
is the one a person is dragging while the list is in the manual order.

# Context

The maintainer vetoed two defaults on 2026-09-23:

- `T070`, landed as row C of `t070-light-hairline.png`: an uncoloured
  card has a hairline and no shadow; a coloured card keeps Material's
  default shadow. The maintainer chose row D instead: **every card
  flat**, which is what Keep does.
- `F119`'s V5: the card in the hand (the copy that follows the finger)
  is drawn with the selected border and no shadow. The maintainer wants
  the card in hand to have the shadow, so it reads as lifted.

How it is drawn today (main at `cfd1ad4`):

```yaml
mobile/lib/notes/list/widgets/note_card.dart:
  _side (:251-257): selected -> primary, 2 dp; uncoloured -> the
    outlineVariant hairline; coloured -> no border
  _elevation (:262): 0 for an uncoloured card, null (Material's default
    shadow) for a coloured one
mobile/lib/notes/list/masonry_section.dart:287-300:
  the card in hand is a NoteCard(selected: true) handed to FloatingCard
mobile/lib/notes/list/drag/floating_card.dart:
  draws that card on the overlay; adds no shadow of its own
mobile/test/notes/list/note_card_hairline_test.dart:
  pins "coloured card: default elevation" (it changes)
mobile/doc/architecture/settings.md:~146:
  the trap says a coloured note keeps the card's shadow (it changes)
mobile/doc/architecture/notes-list.md:~339:
  "the selected border, solid, no shadow of its own" (it changes)
```

Row D in `T070`'s picture keeps the hairline on an uncoloured card and
takes the shadow off every card. This task keeps the hairline as it is
and keeps the selected border on the card in hand; both are open to the
maintainer's veto. The card in hand takes the checklist row's lift
from `F132` (`RowInHand`: elevation 6, a light halo in dark). The
executor renders frames, light and dark, at rest and in hand, for the
maintainer to judge before review (`30-plan.md`).

# Goal

The notes list looks like Keep's: flat cards, and a shadow only on the
card being moved.

# Acceptance Criteria

- No card in the notes list, the archive, a label view or the trash has
  a shadow, coloured or not, in light and in dark.
- An uncoloured card keeps its hairline; a selected card keeps its
  border.
- During a manual-order drag, the card in hand has a shadow. It goes
  when the card is dropped or the drag is cancelled.
- `note_card_hairline_test.dart` says a coloured card is flat, and a
  widget test says the card in hand has a shadow while the cards in
  the list do not. Each is seen red first.
- `settings.md` and `notes-list.md` state the new rule.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- The maintainer's answers, 2026-09-23 evening (T070 vetoed, row D;
  F119 V5 vetoed)
- `T070`'s `50-result.md` and `30-plan.md` (rows A-F); `F119`'s
  `50-result.md` and `30-plan.md` (V5)
- `mobile/lib/notes/list/widgets/note_card.dart:251-262`
- `mobile/lib/notes/list/masonry_section.dart:287-300`
