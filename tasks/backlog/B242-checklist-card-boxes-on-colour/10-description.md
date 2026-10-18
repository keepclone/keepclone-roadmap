# Keep a checklist card's boxes visible on a coloured note

# Abstract

On a coloured note in the notes list, a checklist card's preview draws
its boxes in a faint grey on the card's colour. On an imported colour
moved to the bound in light the boxes fall to about 2.7:1, under the
3:1 an icon owes, so they are hard to see. The editor draws the same
boxes in the note's text colour since `T108`; the card should match
it, and a Default card should look as it does today.

Example: a note imported with a very dark brown (`#261A0D`) is shown
in light on that colour moved to the bound. Its card lists "Bread",
"Milk", "Eggs" with a box before each. The words read well; the boxes,
at 2.72:1, are a faint grey that is hard to see on the card.

# Context

Found executing `T108` on 2026-10-18 (its `30-plan.md`, row V8, and
its `50-result.md`, Follow-up). `T108` kept the card out of its scope:
the card is another slice (`list`), and `B199` was changing the card at
the time. `B199` has since landed (done, `08e5928e` on `main`).

```yaml
code, at 89a03e26:
  mobile/lib/notes/list/preview/card_preview_view.dart
    66-72    _PreviewRowView: the box, Icons.check_box_outline_blank,
             in onSurfaceVariant, whatever the card's colour
    20-35    CardPreviewView: takes the plan only, nothing about the fill
  mobile/lib/notes/list/widgets/note_card.dart
    313      build: the card's fill, NotePalette.surfaceOf
    403      CardPreviewView(plan: preview): the fill is not handed down
slice: mobile/list (cairn context); it may reach colour/note_palette.dart
binds: ADR-0033 (a note's colour, rendered per brightness)
```

**The measure.** `T108` measured `onSurfaceVariant` on the fills
`NotePalette.surfaceOf` gives, which is the fill the card draws too
(`50-result.md`, "The measure"). As an icon it owes 3:1:

```yaml
onSurfaceVariant, worst ratio:
  light:  4.46:1 on Peach (the eleven) / 2.72:1 on an imported colour
  dark:   3.94:1 on Fog (the eleven)   / 3.92:1 on an imported colour
```

So the boxes miss 3:1 only on imported colours in light. The eleven
colours of the palette clear it in both brightnesses.

**The shape is settled elsewhere.** `B110` (picture tiles) and `B199`
(the play mark) draw a card's marks in `onSurface` on a coloured fill.
`T108` (in review) does the same for the editor's checklist box: on a
fill the box is `onSurface`, on Default it keeps `onSurfaceVariant`.
The card has no ticked rows (`T108`, V8), so RFC027's exception for a
ticked row (a 0.65 dim) does not arise here.

`T108` also widens the colour test's text claim in
`mobile/test/notes/colour/note_palette_contrast_test.dart` and names
the editor's readers in its file doc. If this task names the card's
box there too, the second of the two to land rebases. That is not a
dependency.

**Keep.** Keep's card on a colour was not compared on a device here.

**Proposed home:** no milestone. `T108`'s plan said to fold it in after
`B199` lands; `B199` has landed, so it can go into the milestone that
holds the next colour work on the notes list.

# Goal

On a coloured card, in light and dark, a checklist preview's boxes draw
the note's text colour (`onSurface`) and clear 3:1 on every fill, the
eleven and imported. A Default card draws them as today. Their size and
place do not change.

# Acceptance Criteria

- On a coloured card, light and dark, the preview's box is `onSurface`;
  on a Default card it is `onSurfaceVariant`. A widget test reads both,
  and its coloured claims were seen red on the code before the change.
- The box clears 3:1 against the card's fill on the eleven and on the
  imported grid, in both brightnesses, held by a test.
- `mobile/doc/architecture/notes-list.md` says what the card's box
  draws on a coloured note, and why.
- Frames of a checklist card on a coloured note, light and dark, before
  and after; a Default card unchanged.

# Evidence

- At `89a03e26`: `card_preview_view.dart:71`, the box's colour is
  `colorScheme.onSurfaceVariant`; `note_card.dart:403` hands the preview
  no fill.
- `T108`'s `50-result.md`, "The measure": `onSurfaceVariant` at 2.72:1
  on an imported colour in light, on the fills `surfaceOf` gives.
- `T108`'s frames under `artifacts-89a03e26/` show the editor's box
  moving from the faint grey to the note's text colour; the card is not
  in them.
