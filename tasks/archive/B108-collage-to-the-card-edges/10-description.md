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
  Today the `Card` clips nothing (`clipBehavior` unset, so `Clip.none`).
- The card's border is painted over its child (`borderOnForeground`,
  `Card`'s default), so the hairline of an uncoloured note and the
  selection's border lie over the picture rather than beside it.
- The rows below the collage keep the card's 12 dp padding.

## What Keep does, and what the shell does, in numbers

Keep draws the collage flush with the card's top and side edges (0 dp),
the card's rounded corners clipping it, and the text below at the
card's own padding. An uncoloured card's hairline lies over the
picture.

The shell today, measured at a 180 dp column (a 360 dp phone, two
columns; the card is 172 dp wide inside its 4 dp margin):

```yaml
collage:        12 dp in from the card's top, left and right; 148 dp wide
title:          8 dp below the collage (attachmentGridGap)
one 4:3 photo:  148 x 111 dp; the card 199 dp tall with its margin
three 4:3:      48 x 36 dp each; the card 124 dp
```

After this task, by the same arithmetic: the collage 172 dp wide at the
card's top, the title 12 dp below it; one 4:3 photo 172 x 129 dp and
the card 209 dp (+10); three, 56 x 42 dp each and the card 122 dp (-2).

# Goal

A card with pictures draws its collage flush with the card's top and
side edges, clipped to the card's rounded corners, and the list's
height prediction still matches the drawn card.

# Acceptance Criteria

- The collage starts at the card's top edge and spans its full width.
  The title, preview and label strip keep their 12 dp padding; the
  title sits the card's 12 dp below the collage (was 8 dp), which is
  where the editor's title sits below its own (`NoteCollage.gap`).
  Open to veto.
- The hairline of an uncoloured card and the selection's border are
  drawn over the picture, and the rounded corners clip it, in light
  and dark; the maintainer judges this from rendered frames.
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

- Device check of 2026-09-24, a debug build of main at `044e912`, by
  the maintainer on a Galaxy S23: `F116` step 1 (a picture from the
  gallery, the card behind the editor) passed; the card's collage sat
  inside the card's padding, where Keep draws it to the card's edges.
  `F116`'s result records it
- `mobile/lib/notes/list/widgets/note_card.dart`,
  `NoteCardGeometry` and the card's `Padding`
- `mobile/lib/notes/list/layout/note_card_metrics.dart`
- `F116`'s `50-result.md` (Follow-up) and `30-plan.md` (D12);
  `F112` (archive)
- The numbers above: `NoteCard` laid out at a 180 dp column by a
  throwaway widget test on `9b01edf`, with one and with three
  1000 x 750 pictures
