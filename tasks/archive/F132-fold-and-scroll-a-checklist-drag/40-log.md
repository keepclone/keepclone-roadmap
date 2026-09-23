# F132 — log

## Baseline (19db648, before the first edit)

```text
fvm dart format .     Formatted 178 files (0 changed)
fvm flutter analyze   No issues found!
fvm flutter test      +1207: All tests passed!
grep EdgeDraggingAutoScroller mobile/lib/notes/editor/   nothing
grep notes/list mobile/lib/notes/editor/                  nothing
```

## Drift against the plan (written at 9890705)

- Since 9890705 only `note_checklist_body_test.dart` changed among the
  plan's files (B070 at cfd1ad4, F140 at 19db648 added tests); the body,
  `drag/` and `checklist_row.dart` are as the plan read them, so every
  line reference in the description still holds.
- F140: the screen passes `readOnly: !acceptsEdits`, and the body offers
  no handle while it is set, so a locked note starts no drag with no
  change here. What F140 does add is a note that locks *mid-drag*: the
  handle goes, its recognizer is disposed, and
  `MultiDragGestureRecognizer.dispose` never calls the drag's `cancel`.
  The body therefore ends a live or held drag in the build that sees
  `readOnly`. Not in the plan; inside its files.
- B079 and F139 touch none of the plan's files.
- The plan holds; no stop.

## Decisions taken inside the plan

- The hold lets go on "the first note drawn after the send completes"
  as the plan says, keyed by identity: the note drawn when the send
  completes is recorded, and the next different one lets go. If the
  note is already a different one by then (another device's edit drawn
  while the send was in flight), it lets go at once rather than wait
  for a draw that may not come. A send that throws lets go and rethrows.
- The X while the drop is held follows the axis rule of the drag it
  ended: none after a vertical drop, the lift-time X after a sideways
  one — so the X does not blink out and back between release and
  answer.
- Dark mode: a black shadow does not show on the dark ground, so the
  shadow is cast in `onSurface` at 35 % (a halo), `frontend/`'s rule
  ("light casts a shadow and dark cannot"). A colour decision for the
  maintainer; rendered frames are listed in the result.
- The row in the hand is clamped to the scroll view's box, measured at
  the lift; the auto-scroller is fed the unclamped rectangle under the
  finger, so pushing past an edge is what scrolls.
- `List item` and the checked section are drawn up by the fold with the
  rows, or a family's fold would leave a hole above them. The label
  chips below the body belong to the screen (not this task's file) and
  keep their place, so on a short note a hole of the folded height shows
  above them during a vertical drag of a family.
- Naming: the checked section already has "the fold" in the body's
  state, so the drag's predicate is `hides` and the row flag `hidden`;
  `foldedHeight` keeps `frontend/`'s name.

## Tests seen red (each mutation applied alone, then reverted)

```yaml
handle wins, edge scrolls:  no touchSlop 0 -> edits [] ; auto-scroller
                            stopped -> Drag gap 21, not 0
family folds:               hides() false, foldedHeight 0 -> visible true
row in the hand:            not in the overlay -> painted inside the body;
                            elevation 0 -> 0.0; surface as wide as the
                            row -> 768, not 800
rows slide:                 settle Duration.zero -> 167, not > 167
no X vertical:              showsClear null (caret decides) -> X found
X kept sideways:            X translated with the row -> 794, not 764
no X on a row without one:  lift-time X ignored -> X found
drop held:                  let go on release -> milk at 167 (old place)
                            each frame; bread at 92 (flat) each frame
```

## Findings for the lead

- The text selection handle (the teardrop after a tap into a row) is an
  overlay entry above the route, so it paints over the row in the hand
  when the row it belongs to is passed under it. Seen in the rendered
  frames; not fixed (the field is `_RowText`'s, and hiding a selection
  handle for a drag is its own question).

## Review (fresh reviewer, 2026-09-23)

Branch `review/F132`: the executor's e207693 rebased onto 314f82c (no
conflict), with the review's changes squashed in, one commit 20bbc48.

### Seams re-derived

```yaml
held drop, released by identity:
  same object notified again: never releases (correct; the reconcile
    hands over a fresh Note per read in production)
  send completes, no build follows: cannot happen while the note takes
    edits, because `_checklist` wants a reconcile after every send; a
    reconcile whose read throws draws no note, and the hold stays until
    the next note (finding, below)
  a note drawn while the send was in flight: DEFECT. Nothing is read
    while an edit is in flight (`_inFlight`), so such a note was read
    before the drop reached the core (a remote reconcile already running
    at the release; the usual FIFO order). The executor's rule let go at
    once on it, drawing the row at its old place for a round trip.
    Fixed: the hold waits for a note other than the editor's at
    completion.
lock mid-drag (F140): the screen swaps RaiseKeyboardOnTap for a Listener
  on trash, so the body is remounted and its state (drag, portal,
  auto-scroller) disposed; the body's `readOnly` branch is reached only
  if readOnly flips while the body stays. Kept (the body does not count
  on its parent), now tested at the body; the screen path is tested
  too. Live or held, nothing is sent after the lock.
fold: hidden once vertical, rows below and the tail drawn up by the
  folded height, extent unchanged; as frontend's line_reorder_drag.
X under B070: the X column keeps its width in every state (shown false
  draws the same SizedBox), so no field re-wraps and no region moves;
  focus stays through the overlay and the fold.
auto-scroller: fed the unclamped rectangle under the finger in global
  coordinates, re-armed from onScrollViewScrolled (it stores the target
  relative to the scroll origin and would stop otherwise).
frontend and the caret: frontend did not unfocus at the drag's start
  (no unfocus in line_reorder_*); unfocusing would close the keyboard
  and break V5 (the lift-time X). Hiding the handles is the cheap fix.
```

### Gate runs

```text
before changes: format 0 changed; analyze clean;
  full suite x3: +1226 all passed (3/3); test/notes/editor x5: +340 (5/5)
after changes:  format 0 changed; analyze clean;
  full suite x2: +1231 all passed; test/notes/editor x3: +345 all passed
done greps: EdgeDraggingAutoScroller one file; notes/list nothing;
  frontend core list input open_note_editor checklist_fields untouched
```

The executor's one unexplained failure did not recur in 13 runs (5 full,
8 editor); the fakes answer with no timers and every drag test ends in
pumpAndSettle, so no timer or animation is left running.

### Mutations (each alone, reverted)

```yaml
handle keeps the default slop:         RED  edits [] not [Drag 29 gap 0]
auto-scroller off:                     RED  Drag gap 21, not 0
no fold (hides false):                 RED  visible true
no fold (foldedHeight 0):              RED  food at 311, not 215
row moved in place, not the overlay:   RED  painted inside the body
elevation 0:                           RED  0.0
surface only the row's width:          RED  768, not 800
no slide:                              RED  167, not > 167
X follows the caret during the drag:   RED  X found
X always on the dragged row:           RED  X found
X moves sideways with the row:         RED  794, not 764
drag cleared on release:               RED  milk at 167 each frame
review additions:
  handles left at the lift:            RED  handles visible
  readOnly ignored mid-drag (body):    RED  painted above the body
  let go on a note read in flight
    (the executor's rule):             RED  milk at 167 each frame
  hold never let go:                   RED  second drag not taken
```

The screen-level trash test stays green with the body's readOnly branch
removed (the remount ends the drag); it guards the behaviour, not the
branch.

### Changes

- `note_checklist_body.dart`: the hold records the editor's note when
  the send completes and lets go on the next one drawn; the "let go at
  once" branch is gone. The focused row's selection handles and menu
  are hidden at the lift (`EditableTextState.hideToolbar`); the caret,
  focus and keyboard stay.
- Tests: the caret's handles hidden at the lift; a note trashed on
  another device mid-drag (screen) and `readOnly` mid-drag (body); an
  answer that comes at once lets go and the next drag is taken; a note
  read before the drop reached the core does not let it go (`_Gate`
  holds edits too now).
- `editor.md`: the held-drop trap says what lets go and what does not;
  the `drawn:` row names the hidden handles.
