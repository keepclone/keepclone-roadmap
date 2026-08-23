# Plan

## Analysis

### What is there today

`F008` built the mode and one half of the gutter.

```yaml
notes/domain/checklist_view.dart:
  the mode's rules and its four commands (show, hide, uncheckAll,
  deleteCheckedItems, setChecked), built per frame over an EditorState,
  holding no state. `lines` walks the document at any depth: a line is a
  node that carries a delta
note_editor/note_editor_style.dart:
  noteBlockComponentBuilders(theme) -- AppFlowy's map with the five
  text builders replaced. `_boxed` sets `showActions = _lineTakesABox`
  and `actionTrailingBuilder = NoteCheckbox`
note_editor/widgets/note_checkbox.dart:
  the box; one per line, one body-line tall, refuses the tap on a note
  that may not be written
note_editor/note_editor_screen.dart:
  builds the map per frame from Theme.of(context), passes
  `blockWrapper: dimCheckedLines` and `editable: !readOnly`
```

### The four facts the shape falls out of

**1. `blockWrapper` reaches top-level blocks only.** `PageBlockComponent`
maps over `node.children` and wraps each with it
(`page_block_component.dart:73` and `:120`). Nested lines never see it. So
the drag rendering cannot ride there - it hangs off the *builders*, whose
output `renderer.build` produces for every node at every depth
(`block_component_service.dart:157`), nested children included:
`BlockComponentState.build` renders them through
`renderer.buildList` (`block_component_widget.dart:130-151`).

**2. A block cannot be built twice.** `Node.key` is a `GlobalKey`
(`node.dart:108`) and every builder passes it as the widget's key. A
floating copy of the dragged row - the shape `notes_list_screen.dart` uses
for a card - would duplicate that key and throw. The lifted row therefore
has to be the *same element*, moved: `OverlayPortal` keeps it where it is in
the element tree, so providers and `Scrollable.of` still resolve, while its
render object is re-parented into the overlay.

**3. A `Transform` above a node poisons any rect read through it.**
`localToGlobal` walks ancestor transforms, so the moment the preview starts
translating lines, a rect measured off `node.key.currentContext` is the rect
the preview put there. A size is not affected by a transform; a position is.

**4. The always-visible slot is `actionTrailingBuilder`.** The one beside
it, which `F008` reserved for this handle, is behind a `MouseRegion`
(`block_component_action_wrapper.dart:74`) and stays empty. The handle goes
in the trailing slot with the box, which is also what makes them one gutter
for `F010` to indent.

### What it costs elsewhere

Nothing on the wire. A move is `Transaction.moveNode`, which is a delete and
an insert of the same node object (`transaction.dart:130`), so it reaches
`EditorSession._onTransaction` like every other edit and is persisted and
queued by the machinery already there.

## Implementation Strategy

Eight pieces, each owning one thing:

```yaml
checklist_view.dart:        moveLine -- the transaction, and its no-op rule
line_reorder_drag.dart:     the drag as a value: extents + pointer -> target
line_reorder_controller.dart: the session: grab, aim, auto-scroll, drop
widgets/note_drag_handle.dart: the handle, its recognizer, its semantics
widgets/note_line_gutter.dart: handle + box, one leading gutter
widgets/reordering_line.dart:  per block: shift aside, or lift into overlay
note_editor_style.dart:     hands both to the five builders
note_editor_screen.dart:    owns the controller, supplies the note's colour
```

### The gesture

An immediate multi-drag recognizer on the handle, through a
`RawGestureDetector` - what Flutter's own `ReorderableDragStartListener`
uses, and for the reason it uses it: it claims the arena on the pointer
down, before the scroll view's slop and before AppFlowy's long press, so a
drag that starts on the handle can never come out as a scroll or as a text
selection. A `PanGestureDetector` would have to win a fight it does not
reliably win.

### The preview

While a drag runs, every line of the dragged node's *sibling list* is drawn
translated: the lines between the origin and the target by one dragged-line
height, in the direction that opens the gap, and everything else by nothing.
The dragged line's own slot keeps its height and renders nothing, and the
line itself is hoisted into the overlay under the finger. Total extent is
therefore unchanged for the whole drag, and so is the scroll.

The translation is animated per line, so a re-aim reads as the lines moving
aside. `SettlingCard`'s figures - 180ms, `Curves.easeOut` - are the app's
answer to this question already; take the numbers, not the widget, which
animates a *layout* change back to zero and is the wrong shape here.

**Geometry is captured at the grab and re-anchored only by the scroll.**
Positions come from one measurement taken before any transform exists, plus
`scrollableState.position.pixels - startScrollOffset` - the rule
`NoteReorderDrag` already follows and for the same reason (fact 3 above). A
sibling that scrolls into view mid-drag is placed by stacking its measured
height onto the neighbour whose position is known; sizes stay honest under
a transform, positions do not.

### The drop

`ChecklistView.moveLine(line, toIndexAmongSiblings)`: one transaction, a
no-op when the index would not move the line, and the caret re-read off the
node it was in rather than off the path it was at - capture the node before,
read its `path` after, because the node object survives the move and the
path does not. Whatever the keyboard then does is the editor's own default;
nothing here steers it.

**The row does not fly home.** On release the overlay child goes and the
line appears in its slot, which is where the gap already was - at most half
a line from the finger. Material animates its proxy home; the difference is
not worth a second animation controller here. If it reads as a jump on a
device, the route out is to tween the overlay child from the finger to the
slot before dropping it, which is the same 180ms.

**A version arriving mid-drag ends the drag.** `EditorSession` replaces its
whole `EditorState` when the account hands it a newer note
(ADR-0030), and the controller is holding `Node`s out of the old one. So
it cancels on a new `EditorState` and on dispose: the preview goes, the
overlay child goes, and nothing is written.

### Shapes rejected

```yaml
a floating copy on an OverlayEntry:
  what the notes list does, and impossible here -- Node.key is a GlobalKey
a plain-text stand-in in the overlay:
  no GlobalKey clash, but the lifted row would lose its inline formatting,
  its box and its strike, so it would not be the line the user grabbed
translating the lifted row in place, no overlay:
  simplest, and rejected with the reason recorded: a row dragged downward
  paints under the rows below it, because a later sibling paints later
riding blockWrapper:
  reaches top-level blocks only (fact 1), and this task moves nested lines
  among their siblings too
a real gap in the layout (SizedBox) instead of a transform:
  moves the siblings for real, so every re-aim re-lays-out the list and
  feeds its own input back into the target
```

## Files to Modify

| File | Why it changes |
|---|---|
| `frontend/lib/notes/domain/checklist_view.dart` | gains `moveLine` - the mode's fifth command, one transaction, no-op when it would not move, caret carried |
| `frontend/lib/notes/presentation/note_editor/line_reorder_drag.dart` | **new.** The drag as a value: the sibling extents, the grab, the scroll at the grab, and the target index it resolves to. No widget, no render object |
| `.../note_editor/line_reorder_controller.dart` | **new.** `ValueNotifier` over that value: captures the geometry on the grab, re-aims on a move and on a scroll, runs `EdgeDraggingAutoScroller`, applies the drop |
| `.../note_editor/widgets/note_drag_handle.dart` | **new.** The handle: the glyph, the immediate multi-drag recognizer, the semantics label and the two move actions |
| `.../note_editor/widgets/note_line_gutter.dart` | **new.** Handle then box, one gutter; on a note that may not be written the handle is absent and its width reserved |
| `.../note_editor/widgets/reordering_line.dart` | **new.** What each line is wrapped in while a drag runs: translated aside, or hoisted into the overlay with its dim re-applied |
| `.../note_editor/widgets/note_checkbox.dart` | doc only: it no longer rides in the trailing slot on its own, it rides in the gutter |
| `.../note_editor/note_editor_style.dart` | `_boxed` builds the gutter instead of the box and wraps the builder's widget in `ReorderingLine`; `noteBlockComponentBuilders` takes the controller and the note's surface colour |
| `.../note_editor/note_editor_screen.dart` | owns the controller for the screen's lifetime, passes it and `noteColour` into the builders |
| `frontend/lib/core/theme/app_theme.dart` | `noteDragHandle` beside `noteCheckbox` |
| `frontend/doc/architecture/editor.md` | ADR-0006's paragraph ends "what is left is the ordering: drag-to-reorder items, and checked items sinking", with `super_editor` and `flutter_quill` named as the spike if it fights us. Half of that is now answered, and answered without touching the editor |
| `frontend/doc/architecture/editor-screen.md` | the checkbox section gains what the handle is and how the preview is drawn; the `actionTrailingBuilder` trap's closing sentence is replaced by what shipped; new traps for facts 2, 3 and the dim |
| `frontend/test/notes/checklist_view_test.dart` | `moveLine` |
| `frontend/test/notes/line_reorder_drag_test.dart` | **new.** The target arithmetic |
| `frontend/test/notes/note_line_reorder_test.dart` | **new.** The gesture end to end, over a real editor |
| `frontend/test/notes/note_checkbox_test.dart`, `note_editor_style_test.dart`, `note_editor_line_pitch_test.dart`, `note_typing_test.dart`, `note_editor_screen_test.dart` | the builders take two more arguments; the gutter is what the box now sits in |

## Task Checklist

1. **Baseline.** `fvm flutter analyze` and `fvm flutter test` before the
   first edit; write the figures into `40-log.md`.
2. **`ChecklistView.moveLine`,** with its tests: a line moves among its
   siblings; a line with children takes them along; the index is read in the
   post-removal space, so a move by one slot in either direction actually
   moves; an index that would not move the line writes nothing; the caret is
   in the same line at the same offset afterwards, whether it was in the
   moved line or in one the move shifted past.
3. **`LineReorderDrag`,** with its unit tests: which slot a pointer is in,
   what a scroll under a stationary finger does to that answer, and that a
   pointer over the dragged line's own slot resolves to no movement rather
   than flickering between the two sides of it.
4. **`AppTheme.noteDragHandle`** - a step below the text, as the box is.
5. **`NoteDragHandle`**: `Icons.drag_indicator` at the box's glyph size,
   in a column 24 wide against the box's 26, and one body line tall so no
   line grows around it (`B015`); the immediate multi-drag recognizer; a
   semantics label and `Move up` / `Move down`, each absent at the end it
   cannot move towards.
6. **`NoteLineGutter`**: the handle then the box. On `editorState.editable
   == false` the handle is gone and a box of its width stands in its place,
   so the boxes of a trashed note sit where a writable note's do.
7. **`ReorderingLine`** and the `_boxed` change: the gutter in the trailing
   slot, and every one of the five builders' widgets wrapped. A ticked line
   lifted into the overlay carries its own dim - the `blockWrapper`'s
   `Opacity` is in the list, not in the overlay.
8. **`LineReorderController`**, and the screen owning one: grab, aim,
   auto-scroll at the edges with Material's velocity scalar, drop, and
   cancel. `noteBlockComponentBuilders` takes it and the note's surface
   colour, both required, so a call site cannot silently ship a note with
   no handles.
9. **Widget tests** over a real editor: the handle is there with the boxes
   on and gone with them off; gone on a read-only note with the boxes still
   in column; a drag across two lines reorders the document and only the
   document; the lifted line is in the overlay and its slot is empty; a
   drag that ends where it began leaves the document untouched; one undo
   puts the order back; `Move up` on the first line is not offered; and a
   version replacing the editor state mid-drag ends the drag and writes
   nothing.
10. **The docs and the comments**, in the same pass: the new section in
    `editor-screen.md`, the `actionTrailingBuilder` trap's closing sentence,
    `_boxed`'s own comment in `note_editor_style.dart` (both still promise
    the hover-gated slot to this task), `NoteCheckbox`'s sentence about
    which slot it rides in, and `editor.md`'s "what is left is the
    ordering".
11. **The gate**, all of it.

## Boundaries

- **Nesting is not touched.** No indent, no outdent, no drop into another
  parent, no folding a parent's children into the lifted row, no sideways
  gesture. A drag moves a line among the siblings it already has. `F010`
  owns all of it, including the cross-scope rules the user described on
  2026-08-23 - a child dragged past the end of its scope landing at root
  indentation, a parent folding its children into the lifted row and
  unfolding them on drop. Those are not written into `F010` yet.
- **`dimCheckedLines` and the `blockWrapper` hook stay exactly as they are.**
  They reach top-level blocks only; that is *why* the drag hangs off the
  builders. Do not move the dim into the builders "while we are here" - it
  would change what `F008` shipped and what its traps describe. The lifted
  row re-applies the dim; it does not replace it.
- **`NoteCheckbox` gains a neighbour, not a change.** Its size, its tap
  rule, its refusal on a read-only note and its semantics stay; only the
  sentence naming which slot it rides in is corrected.
- **The notes list is not touched** - `notes_list_screen.dart`,
  `note_reorder_drag.dart`, `masonry_layout.dart`, `settling_card.dart`.
  Its reasoning is worth reading and its numbers worth reusing; its files
  are not this task's.
- **No new dependency.** `EdgeDraggingAutoScroller` and `OverlayPortal` are
  both in `package:flutter`.
- **Nothing crosses the wire.** No schema change, no `NoteService` change,
  no outbox change, no new field in `content_json`. The order is node order
  and is already there.
- **`todo_list` stays unused**, and no node type is introduced (ADR-0007).
- **Character and command shortcuts are `F062`'s.** Whether `Tab` still
  indents is that task's question, decided against what `F010` builds.
- **No haptics.** Considered and declined by the user on 2026-08-23.
- **The card and the list preview are `F057`'s.** A reordered note's card
  shows its lines as text, in the new order, and that is all.

## Definition of done

```sh
cd frontend && fvm dart format .
cd frontend && fvm flutter analyze     # No issues found!
cd frontend && fvm flutter test        # all green, and above the baseline
```

```sh
# the lifted row is the same element moved, never a second copy
grep -rn "OverlayPortal" frontend/lib/notes/presentation/note_editor/

# the handle rides in the gutter, beside the box
grep -n "NoteDragHandle" \
  frontend/lib/notes/presentation/note_editor/widgets/note_line_gutter.dart

# the move is the mode's command, not the widget's
grep -n "moveLine" frontend/lib/notes/domain/checklist_view.dart

# the hover-gated slot is still empty: nothing assigns to it
grep -n "actionBuilder =" \
  frontend/lib/notes/presentation/note_editor/note_editor_style.dart

# neither the doc nor the code still promises the handle to the hover-gated
# slot: both sentences say what shipped instead
grep -n "handle goes" frontend/doc/architecture/editor-screen.md
grep -n "F009" \
  frontend/lib/notes/presentation/note_editor/note_editor_style.dart

# the editor's own page no longer calls the ordering unbuilt
grep -n "What is left is the ordering" frontend/doc/architecture/editor.md
```

The last four must print nothing.

## Risks

**A block laid out inside the overlay may not behave like one inside the
editor.** `OverlayPortal` keeps the element where it is, so `context.read`
and `Scrollable.of` resolve as before, but the render object is re-parented:
it takes the overlay's constraints, not the note's, so the lifted row needs
the width measured at the grab. What shows it: an unbounded-width assertion,
or a lifted row that re-wraps to a different number of visual lines than the
one it was cut from. Route out, written down here rather than rediscovered:
translate the row in place and accept that a row dragged downward paints
under the rows below it - which is nearly invisible, because the gap that
opens is where the row is.

**The layer link stays behind.** `BlockComponentContainer` wraps every block
in `CompositedTransformTarget(link: node.layerLink)`, and that stays in the
list while the content renders in the overlay. Anything following the link
mid-drag would point at the empty slot. Nothing does today - the mobile
selection toolbar and handles are not up during a drag - but a selection
handle stranded at a line's old position is what it would look like.

**Target oscillation.** Reading positions live, through the transforms the
preview itself applies, is a feedback loop: the gap flickers between two
slots under a finger that is not moving. The captured-geometry rule is what
prevents it, and `LineReorderDrag`'s test for a pointer over the dragged
line's own slot is what pins it.

**The insertion path is in the post-removal index space.** `moveNode`
deletes and then inserts, so an index taken before the delete is one too
high on one side. The symptom is the classic one: dragging a line down by
exactly one slot does nothing.

**A sibling that is not built cannot be a target.** The note is a
`ScrollablePositionedList` and only builds what is near the viewport, so a
line 40 items away has no height to aim at until auto-scroll brings it in.
Accepted: the drag re-aims as the note scrolls under it.

**Only a device answers these**, and none of them is in the gate: whether a
24dp handle beside a 26dp box is grabbable without the two being confused on
a phone; whether 180ms keeps up with a finger here as it does on the list;
whether the lifted row needs an elevation to read as lifted over a coloured
note; and what a screen reader actually announces for the two move actions.
