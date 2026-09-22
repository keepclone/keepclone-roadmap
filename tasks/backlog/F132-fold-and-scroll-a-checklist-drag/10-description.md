# Fold a dragged family to its head and scroll the note under a drag

# Abstract

Dragging a checklist item with children lifts the whole block, and
holding a drag near the screen edge does not scroll the note, so a long
checklist cannot be reordered past what is on screen. The old client
folded the family and auto-scrolled.

# Context

```yaml
a family in the air:
  the person drags "tent" with "pegs" and "poles" under it. mobile/
  lifts all three rows as one tall block; frontend/ folded the
  children into the head row while it was held, so what is in the
  hand is one row the size of every other, and unfolded it on drop.
a drag at the edge:
  the person drags the last item of a checklist longer than the
  screen towards the top. The note does not move, so the item can go
  no higher than the first row on screen. frontend/ drove an
  EdgeDraggingAutoScroller from the drag's pointer.
```

Keep does both: a dragged parent shows as one row, and the list scrolls
while an item is held against the edge.

The two are one piece of work because they meet in the same place: the
fold changes the extent a drag moves through, and the auto-scroller
moves the rows under a pointer that has not moved, so the gap under the
finger has to be re-read on every scroll tick. `frontend/` answered
that by keeping the fold as paint (the note's extent and scroll never
change) and keeping the last pointer position.

Open: whether the fold is paint here too, given that `mobile/` draws a
field per row, and whether the gaps the core answers for the drag
(`F133`) change when the family is folded.

# Goal

A family is dragged as one row, and a drag held near the edge scrolls
the note until the person lets go or the note ends.

# Acceptance Criteria

- While a family is dragged its children are folded into the head row;
  on drop they unfold where the core put them.
- A drag held near the top or bottom edge scrolls the note, and the gap
  under the finger follows the scroll.
- A checklist taller than the screen can have its last item dragged to
  the top in one gesture on a handset.
- Widget tests for the fold and for the scroll, seen red first.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F114`'s `50-result.md` — "a dragged family" and "a drag near the
  edge"
- `frontend/lib/notes/presentation/note_editor/line_reorder_drag.dart`
  — the fold, and why it is paint
- `frontend/lib/notes/presentation/note_editor/line_reorder_controller.dart`
  — the edge auto-scroller
- `mobile/lib/notes/editor/drag/` — the drag as it is
