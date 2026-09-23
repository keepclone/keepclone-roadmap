# F119 result

## Commit

```text
feat(notes): let a card be dragged into a new place in its section

Under the manual sort the list had no way to order anything. A held
card now lifts once the finger moves, the others in its section step
aside, and the drop sends one MoveNote naming the two cards either
side of the gap. The core places the note; nothing in Dart orders it.

The neighbours come from the card's own section, null at its ends:
the core does not check that the two it is given are in order, so a
pinned neighbour would land an other card where nobody dropped it. A
drag never pins or unpins, and over the other section it aims at the
nearest end of its own.

The view is paused from lift to answer, so no range redraws a card
under the finger, and the dropped order is held until the answer is
drawn; a refusal slides it back and says so. The dragged card keeps
its element across every re-pack and while scrolled away, because
the gesture runs on its recognizer. Offered only in the notes view
under the manual sort; elsewhere the press still selects.

Closes F119
```

## Summary

The shell owns the drag, which is view state; the core owns the order.
A pure value (`CardDrag`) holds the anchor, the target, the preview
order and the move a drop names over one section's ids. The section
(`MasonrySection`, moved out of the screen) hosts the lift, the copy on
the overlay, the re-pack with its 180 ms slide, the edge auto-scroll
and the held order. The screen decides where a drag is offered, pauses
on lift, sends `moveNote`, resumes in a `finally`, and says a refusal.
A pointer cancel is a drop nowhere; no card lifts while an answer is
out; the drop names the neighbours the person saw, kept only where the
section still holds them (`moveAcross`).
Where to look first: `masonry_section.dart` (`_lift`, `_aim`,
`_dropped`, `_Slot`) and the two new traps in `notes-list.md`.

## Changes

```yaml
lib:
  mobile/lib/notes/list/layout/masonry_layout.dart:
    insertionIndexAt — the card holding the point, else the nearest
    centre, +1 below its centre; above the area is the head, below it
    the tail
  mobile/lib/notes/list/drag/card_drag.dart:
    new; CardDrag (from, target, grab, origin, start scroll; preview
    order, moves, pointer in layout, moveIn, moveAcross) and CardMove
    (ids only, appliedTo)
  mobile/lib/notes/list/drag/settling_card.dart:
    new; paint-only 180 ms easeOut slide from the old slot to the new
  mobile/lib/notes/list/drag/floating_card.dart:
    new; the copy in the hand on the overlay, pointer-transparent
  mobile/lib/notes/list/masonry_section.dart:
    new; the section moved out of the screen, and the drag's host;
    findChildIndexCallback, Opacity(0) slot, keep-alive while dragged,
    cancel as a drop nowhere, no lift while an answer is out, the drop
    naming the neighbours seen that the section still holds
  mobile/lib/notes/list/widgets/note_card.dart:
    onLongPressMoveUpdate / onLongPressEnd / onLongPressCancel on the
    detector that selects
  mobile/lib/notes/list/notes_list_screen.dart:
    _offersDrag (notes view, manual sort), _lifted (clear selection,
    pause), _dropped/_move (one moveNote, resume in finally, sentence)
  mobile/lib/notes/list/layout/masonry_grid_delegate.dart:
    comment names the section as where the layout is built
test:
  mobile/test/notes/list/masonry_layout_test.dart: insertionIndexAt, 7
  mobile/test/notes/list/card_drag_test.dart: new, 17
  mobile/test/notes/list/notes_list_drag_test.dart: new, 30 widget tests
docs:
  mobile/doc/architecture/notes-list.md:
    "Dragging a card" with the SC picture (only e slides), the cancel
    and the no-lift-while-answering rule; traps "A drop's neighbours
    come from the card's own section" and "The dragged card's element
    outlives every re-pack"; a sentence on "one recognizer"; the pause
    list; the sections trap binds masonry_section.dart
  mobile/doc/slices/list/list.md:
    file map (masonry_section.dart, drag/), the neighbours rule among
    the checked claims, dragging no longer listed as missing
```

## Tests

```yaml
gate:
  "cd mobile && fvm dart format .":   0 changed
  "cd mobile && fvm flutter analyze": No issues found
  "cd mobile && fvm flutter test":    1052 passed on 2bf9507
  grep -rniw rank mobile/lib/notes:   nothing
  grep .pinned in mobile/lib/notes/list: selection.dart:75 only
  diff --stat on core, mobile/packages, mobile/lib/core, frontend: empty
red_first: every load-bearing test seen red under the mutation the
  log names (M1-M25)
by_hand: not run here (no device); the list below is for the lead
```

By hand, on the phone (what a widget test cannot see):

1. Lift and carry a card in two columns, then in one. The others slide
   and nothing flickers on the drop.
2. Drag the last note of a long list to the top in one gesture, using
   the edge scroll.
3. Drop a note, then check that the order holds on the second device
   after a pass.
4. Drag an Others card over Pinned. Nothing pins, and it lands at the
   head of Others.

## Documentation

Updated as listed. Left alone: `open_notes_view.dart` gained nothing
(`pause`/`resume` sufficed, as the plan expected); the trash screen's
masonry offers no drag and was not touched.

## Follow-up

- The dropped card appears at its gap the moment the finger lifts,
  from wherever the copy was: a short jump rather than a settle from
  the finger. The old client did the same; the phone check will say
  whether it reads as a flicker.
- A screen reader has no way to reorder a card (the checklist has
  move-up/down actions on its handle; a card has none). Not in F119's
  criteria.

## Device check, 2026-09-24, build 044e912

Walked by the maintainer on a Galaxy S23, with the emulator as the second device.

- Steps 1 to 4: pass.
