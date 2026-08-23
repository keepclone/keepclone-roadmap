# Result

## Commit

```
feat(editor): drag a checklist line to a new place among its siblings

Every line that shows a box now shows a grip in front of it, and the two
are one gutter in the block's always-visible slot. Dragging the grip
moves that line among the siblings it already has, taking whatever is
nested under it along; the lines it passes step aside so the gap that
opens is where it would land, and the line itself rides in an overlay
under the finger.

The order is node order inside the document, so a reorder is one
`moveNode` transaction and one undo, and nothing new crosses the wire.
A note this device may not write shows no grips and keeps their width,
so its boxes stay in the column a writable note's are in. A screen
reader, which cannot drag at all, is offered Move up and Move down.

Closes F009
```

## Summary

`F008` shipped the checkbox and left the gutter half built. This finishes it:
the drag handle joins the box in `actionTrailingBuilder` — the only slot drawn
without a pointer over the line — and the two become the one leading gutter
`F010` will later indent.

Where to look, in the order the drag runs:

```yaml
note_drag_handle.dart:      the grip, and the recognizer that claims the
                            pointer before the scroll view can
line_reorder_controller.dart: the session -- measure at the grab, re-aim,
                            auto-scroll, drop, and every way a drag ends
line_reorder_drag.dart:     the drag as a value; the target arithmetic and
                            how far each line is drawn aside
reordering_line.dart:       what each line does about it: step aside, or
                            lift into an overlay
checklist_view.dart:        `moveLine` -- the one transaction, and its
                            no-op rule
```

Three properties are worth the reviewer's attention, because everything else
falls out of them:

- **The geometry is measured once, at the grab.** The preview translates the
  very lines it would be measured from, so a position read live is the one
  the preview put there and feeding it back loops. Afterwards the only thing
  that moves the captured frame is the scroll offset, which is a number.
- **The lifted line is the same element, moved.** `Node.key` is a `GlobalKey`,
  so the floating *copy* the notes list uses is not available here.
  `OverlayPortal` keeps the block where it is in the element tree and
  re-parents its render object into the overlay — **the note's own overlay**,
  not the route's, so the app bar and the bottom strip stay over it. That
  overlay sits outside the note's inset, because what is carried is a
  full-width row of the note rather than the column its words are set in, and
  the offsets it is placed at are converted into its coordinates: an overlay
  that starts where the screen does hides that conversion entirely.
- **A drag runs vertically only.** The lifted line keeps the column it
  started in however far sideways the finger goes: nothing horizontal has an
  answer yet, and `F010` is what gives the other axis one. Only
  `LineReorderDrag.topLeftAt` will change when it does — nothing that
  resolves a target reads the horizontal at all.
- **`moveLine` counts in the space the line has already left.** `moveNode` is
  a delete then an insert and the transaction transforms the second against
  the first, so an index in the list the line is still in is one too high on
  one side — the classic "drag down by one slot does nothing". The same
  choice makes the no-op rule one comparison.

## Changes

| File | What it now does |
|---|---|
| `notes/domain/checklist_view.dart` | gains `moveLine(line, toIndex)`: one `moveNode`, an index counted among the siblings the line is not in, a no-op when it would not move, and the caret carried by the *nodes* it was in rather than the paths |
| `.../note_editor/line_reorder_drag.dart` | **new.** The drag as a value: the captured centres, the target a pointer resolves to, how far each sibling is drawn aside, and where the lifted line is painted — vertically only, in the column it started in. No widget |
| `.../note_editor/line_reorder_controller.dart` | **new.** The session: measures the siblings at the grab, re-aims on a move and on a scroll, runs `EdgeDraggingAutoScroller`, applies the drop, and ends the drag on a replaced `EditorState`, on the lifted line leaving the tree, and on dispose |
| `.../note_editor/widgets/note_drag_handle.dart` | **new.** `Icons.drag_indicator` in a 24-wide column one body line tall; an immediate multi-drag recognizer through a `RawGestureDetector`; a label and `Move up` / `Move down`, each absent at the end it cannot move towards |
| `.../note_editor/widgets/note_line_gutter.dart` | **new.** Handle then box. On a note that refuses edits the handle is gone and its width stands in its place |
| `.../note_editor/widgets/reordering_line.dart` | **new.** What every line is wrapped in: translated aside over 180ms, or hoisted into an `OverlayPortal` on its own background, under its own shadow, with the ticked dim inside that background rather than around it |
| `.../note_editor/note_editor_style.dart` | `_boxed` builds the gutter; the five text builders are one-line subclasses of the packaged ones that wrap their output in `ReorderingLine`; `noteBlockComponentBuilders` requires the controller and the note's surface colour |
| `.../note_editor/note_editor_screen.dart` | owns the controller for the screen's lifetime, passes it and the note's colour to the builders, ends a drag when a version replaces the `EditorState`, and wraps the editor in `_UnderTheBars` — the note's own overlay, so a lifted line goes under the app bar and the strip instead of over them. The wrap sits outside the note's 16px inset so a carried row can reach both edges, and `HashtagLabelPicker` is hoisted above it so its card keeps the route's overlay and stays over the chrome |
| `.../note_editor/widgets/note_checkbox.dart` | doc only: it rides in the gutter now, and the gutter rides in the slot |
| `core/theme/app_theme.dart` | `noteDragHandle`, the same step below the text `noteCheckbox` takes; and `liftedLine`, what a carried line casts — two shadows, nearly all of it below, and a faint lift instead in dark where black casts nothing |

## Tests

```sh
cd frontend && fvm dart format .       # clean
cd frontend && fvm flutter analyze     # No issues found!
cd frontend && fvm flutter test        # All tests passed! (1533, from 1486)
```

Forty-seven new tests, and the four files they are in answer four different
questions:

- `line_reorder_drag_test.dart` — the arithmetic, with no note under it:
  which slot a pointer is in, that a scroll under a stationary finger moves
  that answer exactly as the finger does, that a sibling the note never built
  is still counted by which side of the line it is on, that the up and down
  thresholds are the same distance, that the shifts always sum to a note of
  unchanged extent, and that the lifted line stays in its column however far
  sideways the pointer goes.
- `note_line_reorder_test.dart` — the gesture, over a real editor: the handle
  is there with the boxes and gone without them; gone on a read-only note with
  the boxes still in column; a drag reorders the document and leaves every
  line otherwise identical; the lifted line is under an `OverlayPortal` and
  follows the finger vertically — keeping its column and its width against a
  finger dragged well off to the side — while its own slot keeps its place
  and its height; the
  lines it passed have moved by exactly one line; nothing is written until the
  finger lifts; a drag that ends where it began writes nothing; one undo puts
  the order back; the two screen-reader moves are offered exactly where they
  can be taken and one of them moves the line; a replaced `EditorState` ends
  the drag; and so does the lifted line leaving the tree. It also pins what
  the carried line is painted on: a surface that runs the note's full width
  while the line keeps its own column on it, a shadow that is the theme's
  decision in both brightnesses — mostly below it, a hairline above — and an
  opaque surface under a ticked line whose *content* is what fades.
- `note_editor_screen_test.dart` — the one property only the real screen has:
  a lifted line renders inside the note's own box, so the app bar and the
  bottom strip stay over it. Checked by walking the **render** tree, which is
  the only tree an `OverlayPortal` moves anything in, and confirmed to fail
  with the wrap removed.

The reorder harness pumps the editor **under an app bar and beside an inset**,
not at the screen's origin. That is not decoration: an overlay child is
positioned in its overlay's coordinates, and a note whose overlay starts where
the screen does hides every mistake about which frame an offset is in.
- `checklist_view_test.dart` — `moveLine`: both one-slot directions actually
  move, children ride along, a nested line stays nested, one transaction and
  one undo, no write for an index that would not move or one off the end, and
  the caret keeps its line whether it was in the line that moved or in one the
  move shifted past.

**Not covered, and only a device can answer** — the plan says so and it still
holds: whether a 24dp grip beside a 26dp box is grabbable without the two
being confused on a phone; whether 180ms keeps up with a finger here as it
does on the notes list; whether the lifted line wants an elevation to read as
lifted over a coloured note; and what a screen reader actually announces for
the two move actions.

## Documentation

- `frontend/doc/architecture/editor-screen.md` — a new section, "A checklist
  line is dragged by its handle": the gesture and why the handle owns it, the
  read-only gutter, what a drag writes, the preview, and every way a drag
  ends. Four new traps under it — `Node.key` is a `GlobalKey` so a block
  cannot be built twice; a `Transform` above a line poisons every rect read
  through it; an `Opacity` in the note does not reach the overlay; `moveNode`
  takes the path in the list the node is still in. The
  `actionTrailingBuilder` trap no longer promises the hover-gated slot to this
  task — it says what shipped instead.
- `frontend/doc/architecture/editor.md` — ADR-0006's re-evaluation paragraph
  no longer calls the ordering unbuilt. Half of what was left is answered, and
  answered without touching the editor.
- Deliberately left alone: `doc/adr/` — nothing here was a decision that could
  have gone the other way; ADR-0007 already says checklists are a view over
  one content model, and reordering is node order inside that model.
  `doc/toolbox.md` gains no row: no command was added.

## Follow-up

- **`F010` owns the nesting**, including the cross-scope rules the user
  described on 2026-08-23 — a child dragged past the end of its scope landing
  at root indentation, a parent folding its children into the lifted row and
  unfolding them on drop. It also owns **the axis lock**: the same handle
  gains a horizontal meaning, and the first movement is what decides which of
  the two axes a drag is and locks it there for the rest of the gesture.
  Vertical-only is what ships here, so the lock has exactly one place to go.
  None of it is written into `F010` yet.
- **`D008` should record the drag alongside the checklist** when it writes
  ADR-0007 up; the mechanism is in `editor-screen.md` and the decision is
  already ADR-0007's.
- **A drag abandoned by auto-scrolling past its own slot writes nothing**,
  which is honest but is not the same as landing. If it turns out to be
  reachable in ordinary use on a long note, the fix is to let the empty slot
  travel with the target rather than stay where the line started.
