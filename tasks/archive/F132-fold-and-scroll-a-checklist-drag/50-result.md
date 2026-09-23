# F132 — result

## Commit

```text
feat(editor): carry a checklist item as Keep does, and hold its drop

The drag worked but did not feel like Keep's or the old client's: a
family travelled as a tall block, the lifted row passed under the rows
after it, the gap jumped open, the X rode along or showed where it
should not, the dropped row snapped back for a round trip, and on a
note long enough to scroll the scroll view took the pointer first.

The row in the hand is now the row itself in the route's overlay, full
width with a drop shadow; a family folds into its head in paint; the
rows making room slide; the drag never draws an X, and the caret's
handles, which sit above the overlay, are hidden at the lift; the drop
is held in its gap until the note read after the send is drawn, not
one read before it reached the core; the handle asks for no slop and
an edge auto-scroller moves the note under a held finger.

Closes F132
```

Final: branch `review/F132`, one commit 5fa5788 (20bbc48 rebased onto 947ddda, no conflict; mobile gate re-run green) on 314f82c (the
executor's e207693 rebased, the review's changes squashed in; see
`40-log.md`, "Review").

## Summary

All seven findings are paint and gesture in the body, `drag/` and the
row; nothing sorts, ranks or predicts a landing, and the same one
`Drag`, `Indent` or `Outdent` is sent as before.

```yaml
1 fold:      once vertical, the rows under the head draw nothing in
             their slots; every row below, List item and the checked
             section drawn up by their height; gap = the head's height
2 surface:   the row itself in the route's overlay (OverlayPortal), the
             screen's full width, on the scaffold's colour, Material
             elevation 6; in dark the shadow is onSurface at 35 % (a
             halo); held inside the scroll view's box vertically
3 animation: every shift, the fold's included, 180 ms ease-out; the
             folded rows vanish at once; the answer is drawn at once
4 X, vert.:  none on any row
5 X, side:   the row in the hand keeps the X it had at the lift, in its
             own column (only indent, handle, box and words move); no
             other row has one
6 drop:      the drag's picture — the row in its gap, or one step in or
             out — held until a note other than the editor's when the
             send completes is drawn; a note read before the drop
             reached the core does not let it go
—  handles:  the caret's selection handles and menu hidden at the lift
7 scroll:    the handle's recognizer asks for touchSlop 0; an
             EdgeDraggingAutoScroller (velocity 50) scrolls under a
             finger held past an edge, and the aim adds the scroll
```

The frames, rendered by a widget test with Roboto and the app's theme
at 1080 px wide (scratch, not committed; the files are in the
executing agent's scratchpad under `F132-frames/`, re-renderable from
the scratch test beside them):

```text
0 rest       tent / ·pegs / ·poles / food [caret, X] / water / map
1 folding    60 ms after tent is taken 40 dp down: pegs and poles gone,
             food/water/map part-way up; tent on a full-width surface,
             shadow under it, its own slot an empty 48 dp band
2 folded     300 ms: food has slid up 96 dp and is covered by tent in
             the hand (40 dp down, not yet past food's middle, so no
             gap opens); water and map drawn up 96 dp under it
3 past       tent 100 dp down, past food: food slid up into tent's
             slot, tent in the hand below it, shadow along its lower
             edge the full width, map under
4 sideways   caret in food, food 30 dp right: handle, box and word
             moved right, the X still at the right edge, surface full
             width with its shadow; no X on any other row
dark         the same frames; the shadow reads as a faint light halo
             along the row's lower edge instead of black
```

## Changes

```yaml
drag/checklist_drag.dart: the value gains the scroll since the lift,
  the viewport the hand is held in, the fold (hides, foldedHeight,
  tailShift), the head-high gap, handTop, and the held picture
  (restingShift, restingSideways)
drag/dragging_row.dart: DraggingRow draws a row in the hand (portal),
  hidden, or shifted; ShiftedBy slides a shift; RowInHand is the
  surface; RowHandle asks for no slop
note_checklist_body.dart: the lift (slot, portal, lift-time X,
  auto-scroller), the move and scroll re-aim, the held drop and its
  release, the X rule, the tail drawn up by the fold, and ending a drag
  when the note stops taking edits
widgets/checklist_row.dart: `sideways` moves everything but the X;
  `showsClear` lets the drag decide the X
test/notes/editor/drag/checklist_drag_test.dart: the fold, the drop's
  picture, the scroll in the aim, the viewport clamp
test/notes/editor/note_checklist_body_test.dart: the seven behaviours
  as held gestures
doc/architecture/editor.md: the checklist block (drawn, the X, the
  drop, an SD of the held drop); four traps
```

## Tests

```text
fvm dart format .     Formatted 178 files (0 changed)
fvm flutter analyze   No issues found!
fvm flutter test      +1231: All tests passed!   (baseline +1207;
                      review: 3 full runs before its changes, 2 after)
grep EdgeDraggingAutoScroller mobile/lib/notes/editor/   one file (the body)
grep notes/list mobile/lib/notes/editor/                  nothing
git status -- frontend core …/list …/input open_note_editor checklist_fields
                                                          nothing
```

Each load-bearing test was seen red against its mutation; the list and
the red output are in `40-log.md`. The scroll test sets the view's slop
to Android's 8 dp and moves the first 10 dp alone, which is the only
way the handle's old 18 can be seen to lose.

Not run: the phone. The phone check for the maintainer:

- releasing a reorder and an indent with sync running: no frame of the
  row at its old place, no jump when the answer lands
- a 30-item note: the handle takes a vertical drag at once; held at the
  top and bottom edges the note scrolls both ways; the last item
  reaches the top in one gesture
- 1–7 as found on 2026-09-23: family folds and unfolds; the row in the
  hand is over the rows it passes, full width, shadow visible in light
  and dark (the halo); rows slide; no X in a vertical drag; sideways the
  X stays put and only on the row that had it; dragging from a row in
  the middle of a long, scrolled note
- the caret's selection handle (teardrop) gone at the lift, the caret
  and keyboard still there; a tap into the text brings it back
- with another device editing the note, a drop never drawn at its old
  place before the answer

## Documentation

`mobile/doc/architecture/editor.md`: "The handle wins the pointer on
touch" was false and is gone; in its place "The handle asks for no
slop, or a note that scrolls keeps the drag", and three new traps — the
fold in paint, the row in the overlay, the held drop. The slice page is
unchanged: no file was added.

## Follow-up

- Colour decision for the maintainer: the dark halo (onSurface at 35 %
  under elevation 6) is a default, rendered in the frames above.
- A reconcile read that throws after the drop's send draws no note, so
  the held picture stays (and nothing lifts) until the next note is
  drawn. Seen on paper only.
- A reconcile that read the note before the drop but draws it only
  after the send completes (its caret resolve still pending) still
  lets go early: a one-round-trip flicker, rare.
- On a short note, the label chips below the body (the screen's) keep
  their place during a family's fold, so a band of the folded height
  opens above them until the release.
- 00-meta.yml was left at `ready`: the review transition is the
  lead's (`roady task review F132`).

## Device check, 2026-09-24, build 044e912

Walked by the maintainer on a Galaxy S23, with the emulator as the second device.

- Steps 1 to 4: pass.
- Step 5: accepted without being seen.
- The dark-mode halo is accepted for now.
