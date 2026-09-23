# Draw the card's collage to the card's edges, as Keep does

# Abstract

On a note card, the picture collage sits inside the card's 12 dp
padding, so there is a gap above it and on both sides. Keep draws the
collage to the card's top and side edges, with no padding above it.
The editor already draws its collage edge to edge (`F116`).

# Context

## What the code does now

`NoteCard` (`mobile/lib/notes/list/widgets/note_card.dart`) puts the
whole column inside `Padding(padding: NoteCardGeometry.padding)`,
which is 12 dp on every side. The collage (`ReservedAttachmentBoxes`)
is the first child of that column. `F112` built the card this way, and
`F116` filled the collage slot without moving it. `F116`'s result
names the inset as `F112`'s boundary and leaves it (Follow-up).

The editor is different: `F116`'s D12 moved the scroll view's padding
onto the other children, so the editor's collage is full-bleed.

The old client's card also drew the collage inside its padding
(`frontend/lib/notes/presentation/notes_list/widgets/note_card.dart`).
So this is a change toward Keep, not toward the old client.

## What has to move with it

- The card is described twice (the trap at the top of
  `note_card.dart`). `note_card_metrics.dart` predicts the card's
  height and the collage's width from `NoteCardGeometry.padding`.
  The collage is packed at the card's inner width. If the collage
  takes the full card width, both the packing width and the height
  prediction change. If the two descriptions disagree, cards overlap
  on screen.
- The card's rounded corners have to clip the pictures at the top.
- The gap between the collage and the title (`attachmentGridGap`) and
  the padding of the rows below it stay as they are.

# Goal

A card with pictures draws its collage flush with the card's top and
side edges, clipped to the card's rounded corners, and the list's
height prediction still matches the drawn card.

# Acceptance Criteria

- The collage starts at the card's top edge and spans its full width.
  The title, preview and label strip keep their 12 dp padding.
- The top corners of the collage follow the card's corner radius.
- `note_card_metrics.dart` packs the collage at the new width and
  predicts the new height. `note_card_metrics_test.dart` and a widget
  test that compares the predicted and drawn heights pass for cards
  with one, three and six pictures.
- A card without pictures is unchanged.
- `mobile/doc/architecture/` (the notes list page) says the collage is
  full-bleed on the card as in the editor.
- The mobile gate in `CLAUDE.md` is clean.

# Evidence

- Device check of 2026-09-24 on build `044e912`,
  `{keepclone}/screenshots/phone-checks-044e912.md`,
  F116 step 1
- `mobile/lib/notes/list/widgets/note_card.dart`,
  `NoteCardGeometry` and the card's `Padding`
- `mobile/lib/notes/list/layout/note_card_metrics.dart`
- `F116`'s `50-result.md` (Follow-up) and `30-plan.md` (D12);
  `F112` (archive)
