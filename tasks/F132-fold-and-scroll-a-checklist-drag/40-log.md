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
