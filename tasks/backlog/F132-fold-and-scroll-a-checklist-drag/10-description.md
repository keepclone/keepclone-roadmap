# Give the checklist drag the old client's feel: fold, solid feedback, animated gap, the X, no flicker, scrolling

# Abstract

The checklist's drag in `mobile/` works — it lifts, aims and sends one
`Drag`, `Indent` or `Outdent` — but it does not feel like the old
client's or like Keep's: a family is carried as a tall block, the
lifted row is drawn under the rows it passes and casts a shadow, the
gap jumps open, the X travels with the row or shows where it should
not, the dropped row snaps back for a round trip before it lands, and
on a note long enough to scroll the handle loses the pointer to the
scroll view. This is the one task for how the drag behaves on screen.

# Context

The task first held two gaps named in `F114`'s result: a family in the
air, and a drag near the edge. On 2026-09-23 the maintainer drove the
drag on a Galaxy S23 (Android 16, build d9e5509) and found seven
things; those two are 1 and 7, and the other five are the same piece
of work — every one of them is how the drag is drawn between the grab
and the answer, in `mobile/lib/notes/editor/note_checklist_body.dart`
and `mobile/lib/notes/editor/drag/`. The maintainer's findings, by
number, with what `frontend/` did and what `mobile/` does now:

```yaml
1 fold the family:
  seen: the in-flight row shows the parent and its children; it should
    collapse the children for the drag and show them again on release.
  frontend: folded the family into its head as paint — the children
    keep their slots and draw nothing, and everything below the family
    is drawn up by the folded height, so the note's extent and scroll
    never change (line_reorder_drag.dart:112 foldedHeight, :168 hides,
    :215 shiftFor; reordering_line.dart:140 the carried line hidden).
  mobile: lifts the head and every row the answer drew under it as one
    block, and opens a gap that tall (checklist_drag.dart:82
    liftedHeight, :119 shiftOf; note_checklist_body.dart:93 lifted).
2 solid, no shadow:
  seen: the in-flight row looks transparent — other rows show over it —
    and casts a drop shadow; it should be solid and flat.
  frontend: lifted the row into an OverlayPortal, above every line it
    passes, on a surface of the note's own colour
    (reordering_line.dart:151-171) — with a shadow (AppTheme.liftedLine,
    app_theme.dart:239), which the maintainer now does not want.
  mobile: translates the row in place inside the Column
    (dragging_row.dart:28) on a Material of elevation 3 in the theme's
    surface colour, not the note's (:31-35). The row is opaque; the
    likely cause of "the others render over it" is paint order — a row
    later in the Column paints after the lifted one, so dragging down
    passes the row under them.
3 animate the gap:
  seen: the rows open the gap where the drop would land, but jump
    rather than slide; the fold should animate too, and the rows below
    move with it.
  frontend: every shift, the fold's included, went through a 180 ms
    ease-out TweenAnimationBuilder (reordering_line.dart:84, :237-247),
    so the rows below a folding family slid up; the folded children
    vanished at once.
  mobile: a bare Transform.translate on each row, redrawn per pointer
    event (dragging_row.dart:28, note_checklist_body.dart:97-106).
4 no X in a vertical drag:
  seen: the X shows during a reorder; it should not.
  frontend: no rule for the drag — the X shows on the one line the
    selection is confined to (note_line_clear.dart:63-68) and was
    carried with that line.
  mobile: the X shows while the row's field has focus
    (checklist_row.dart:195-197) and rides the row's translate.
5 X stands still in a sideways drag:
  seen: during an indent drag the X should show but keep its place.
  frontend: the whole row, X included, was translated sideways
    (reordering_line.dart:191-214) — not the behaviour wanted.
  mobile: the same; the lifted row's offset carries its X
    (note_checklist_body.dart:101-104).
6 no flicker on release:
  seen: on release the row first draws at its old place, then jumps to
    the new one — for a reorder and for an indent.
  frontend: applied the move to its own document in the same frame
    (line_reorder_controller.dart:222-238) and did not animate the
    shifts back (reordering_line.dart:233-240).
  mobile: clears the drag (note_checklist_body.dart:229) and sends one
    `Drag`, `Indent` or `Outdent`; the rows are drawn from the last
    answer until the reply lands — F114's "a return keeps every row in
    its place until the answer" — so the dropped row snaps back for one
    round trip and then jumps.
7 drag on a note that scrolls:
  seen: once the checklist is long enough to scroll, the vertical drag
    stops working. frontend/ had this and fixed it.
  frontend: two parts. The handle's recognizer asks for no slop
    (note_drag_handle.dart:86, :130; commit f7f0499), because a
    RawGestureDetector does not pass the device's gesture settings and
    the scroll view's own drag recognizer won the arena at 8 px against
    the handle's 18 — a note that fits installs no scroll recognizer,
    which is why short checklists worked. And an EdgeDraggingAutoScroller
    scrolls the note under a drag held at an edge, re-aiming on every
    tick from the last pointer position
    (line_reorder_controller.dart:108-112, :185-217).
  mobile: the handle's ImmediateMultiDragGestureRecognizer keeps the
    default slop (dragging_row.dart:88-97), so it loses to the note's
    SingleChildScrollView (note_editor_screen.dart:266) — the same bug;
    and there is no auto-scroller.
```

Keep does all of it: a dragged parent is one flat row over the others,
the list parts smoothly, the list scrolls while an item is held at the
edge, and a dropped item stays where it was let go.

**The rule stays.** The core answers order and level; `mobile/`
animates and draws. Nothing here sorts, ranks or decides where a row
lands — the gap sent is the one the finger was over, and what the rows
look like after the drop is the core's answer. Holding the dropped row
where it was let go is drawing, not deciding: it is the shell showing
its request until the answer replaces it.

Open, for preparation: whether the fold is paint here too, given that
`mobile/` draws a field per row (frontend/'s reason — a fold in layout
shortens the note and a note scrolled to its end slides out from under
the finger — still holds); what the dropped row is drawn as when the
answer puts it somewhere other than the gap (a refused or reinterpreted
drop, `F133`); and whether lifting the row out of the Column (an
overlay, as frontend/ did) is what fixes 2.

# Goal

Dragging a checklist item feels like Keep's and the old client's: one
flat, solid row in the hand, the others parting smoothly, the X only
where it means something, no flicker on release, and a drag that works
— and scrolls — on a checklist longer than the screen.

# Acceptance Criteria

1. While a family is dragged, its children are folded into the head
   row, so the row in the hand is the head alone; on release they show
   again, under the head, where the core put them.
2. The row in the hand is solid — no row it passes shows through or
   over it — on the note's own colour, and casts no shadow.
3. The rows that make room for the drop slide to their new places
   rather than jumping, and when a family folds for the drag the fold
   itself animates and the rows below move up with it.
4. During a vertical drag no X is shown, on the dragged row or any
   other.
5. During a sideways drag the dragged row's X is shown and stays where
   it stood; only the row's content moves sideways.
6. On release — a reorder or an indent — the dropped row stays where it
   was let go until the core's answer arrives, and only then reconciles
   to the answer; it never draws at its old place in between.
7. On a checklist taller than the screen, a vertical drag from the
   handle takes the pointer from the note's scroll view; held near the
   top or bottom edge it scrolls the note, the gap under the finger
   follows the scroll, and the last item can be dragged to the top in
   one gesture on a handset.
8. Widget tests for each of 1-7, seen red first; 6 against a fake
   whose answer is held back, 7 in a scroll view with more rows than
   fit.
9. `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean,
   and the maintainer drives 1-7 on a handset.

# Evidence

- The maintainer's findings, 2026-09-23, Galaxy S23, Android 16, build
  d9e5509 — the seven quoted in Context
- `F114`'s `50-result.md` — "a dragged family" and "a drag near the
  edge"; its `40-log.md` N12 — "a return keeps every row in its place
  until the answer"
- `frontend/lib/notes/presentation/note_editor/line_reorder_drag.dart`
  — the fold, and why it is paint
- `frontend/lib/notes/presentation/note_editor/line_reorder_controller.dart`
  — the edge auto-scroller and the drop
- `frontend/lib/notes/presentation/note_editor/widgets/reordering_line.dart`
  — the overlay, the surface and the animated shift
- `frontend/lib/notes/presentation/note_editor/widgets/note_drag_handle.dart`
  and commit f7f0499 — the handle winning the pointer on a note that
  scrolls
- `mobile/lib/notes/editor/note_checklist_body.dart` and
  `mobile/lib/notes/editor/drag/` — the drag as it is
