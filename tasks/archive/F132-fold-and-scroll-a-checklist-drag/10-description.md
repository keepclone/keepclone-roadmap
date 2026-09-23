# Give the checklist drag the old client's feel: fold, solid feedback, animated gap, the X, no flicker, scrolling

# Abstract

The checklist's drag in `mobile/` works — it lifts, aims and sends one
`Drag`, `Indent` or `Outdent` — but it does not feel like the old
client's or like Keep's: a family is carried as a tall block, the
lifted row is drawn under the rows it passes, the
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
    cause of "the others render over it" is paint order — a row later
    in the Column paints after the lifted one, so dragging down passes
    the row under them.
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
    and there is no auto-scroller. `mobile/doc/architecture/editor.md`,
    "A drag measures the row, not the field", claims the handle wins on
    touch; it does not, and the claim goes with the fix.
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

## The maintainer's vetoes (2026-09-23)

Two of the preparation's defaults were vetoed. They replace finding 2's
"flat, no shadow" and the sideways half of finding 5:

- **V2, the surface: feel like Keep.** The row in the hand has a drop
  shadow while it is dragged. It spans the full width of the screen, so
  no side border and no edge of its shadow shows at the left or right.
- **V5, the X: never drawn by the drag.** Whether the row's clear
  button (the X) shows is decided when the drag begins, and the drag
  does not change it: if the X was drawn at that moment, it stays where
  it is (it does not move sideways with the row); if it was not drawn,
  it stays absent. The drag never adds an X to a row. Finding 4 (no X
  on any other row during a vertical drag) is unchanged.

Settled in preparation, each open to the maintainer's veto (the plan's
"Open to veto" section): the fold is paint, as in `frontend/`; the
lifted row is the row itself, reparented into an overlay; an answer
that puts the row elsewhere than the gap (`F133`, a refused view) is
drawn at once, without a slide. Rows stay keyed by line: a drag moves
no text, so a row's line is the same before and after its drop, and
keying by identity is `T068`'s.

# Goal

Dragging a checklist item feels like Keep's and the old client's: one
solid row in the hand, full width and with a drop shadow, the others parting smoothly, the X only
where it means something, no flicker on release, and a drag that works
— and scrolls — on a checklist longer than the screen.

# Acceptance Criteria

1. While a family is dragged vertically, its children are folded into
   the head row, so the row in the hand is the head alone and the gap
   is the head's height; on release they show again, under the head,
   where the core put them. The note's scroll extent does not change
   during the drag.
2. The row in the hand is solid — no row it passes shows through or
   over it — on what the note is drawn on, and casts a drop shadow
   while it is dragged. It spans the full width of the screen, so no
   side border or edge of its shadow is visible at either side.
3. The rows that make room for the drop slide to their new places
   rather than jumping, and when a family folds for the drag the rows
   below it slide up by the folded height.
4. During a vertical drag no X is shown, on the dragged row or any
   other.
5. During a sideways drag the dragged row shows its X only if the X was
   drawn when the drag began, and then it stays where it stood; only
   the row's handle, box and words move sideways. A row with no X at
   the start of the drag gets none. No other row shows an X.
6. On release — a reorder or an indent — the dropped row is drawn in
   the gap it was dropped on, at the level it was dropped at, until the
   core's answer is drawn; it never draws at its old place in between.
7. On a checklist taller than the screen, a vertical drag from the
   handle takes the pointer from the note's scroll view; held near the
   top or bottom edge it scrolls the note, the gap under the finger
   follows the scroll, and the last item can be dragged to the top in
   one gesture on a handset.
8. Widget tests for each of 1-7, seen red first; 6 against a fake
   whose answer is held back, 7 in a scroll view with more rows than
   fit and the device's touch slop set below the framework default, as
   Android's is.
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
- `F119` (review, `d91cd8d`) — the card drag on the notes list, whose
  held order and settle this mirrors
