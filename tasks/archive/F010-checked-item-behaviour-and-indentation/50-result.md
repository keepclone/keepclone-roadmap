# Result

## Commit

```
feat(editor): sink a ticked item, and nest one under another

A ticked line drops below the unticked ones into a collapsible
"N checked items" section and comes back to the exact place it held
before, and an item nests one level under the item above it by
dragging its handle sideways.

The order the reader sees has to be the order the document holds:
the caret's hit-test binary-searches the root's children on the
assumption that their rectangles rise with the index, and the
selection service cannot be replaced from outside. So sinking is a
real move, and the note carries a rank per line to come back to.
Nesting is a flat attribute rather than node depth, because a ticked
child leaves its parent and a heading does not render children at
all. Both live inside content_json; nothing new crosses the wire.

Hiding drops the nesting and the order and leaves every line where
the sinking put it, which amends what F008 was accepted on: its
"turning the mode off leaves every line exactly as it was" stays
true of text and formatting and stops holding for these two.

Closes F010
```

## Summary

Finishes Keep's checklist behaviour, and it is three changes that rest on one
model:

```yaml
sinking:  a ticked line moves below every unticked one, into a collapsible
          "N checked items" section; unticking puts it back exactly where it
          was, and the ticked lines read in the note's own order among
          themselves rather than in the order they were ticked
nesting:  one level, by dragging the handle sideways. The whole leading
          gutter and the words after it move as one row
carrying: checking a parent checks every line under it and unchecking it
          unchecks them, wherever they have got to; a ticked child is drawn
          under a copy of its parent inside the section
```

A reviewer deciding where to look should start at
`frontend/lib/notes/domain/checklist_order.dart`: it is the whole model as
arithmetic over a list of lines, and it is what the rest is checked against.
The two facts that decided that model — the caret's hit-test and what a
heading does with children — are recorded as traps in `editor-screen.md`
under *A ticked item sinks, and nests one level*.

**Nothing crosses the wire that did not before.** `indent` and `order` are
attributes inside `content_json`, like `checkboxes` and `checked` before them
(ADR-0001, ADR-0011). No node type was added, no `DocumentRule`, no
dependency, and no packaged service was replaced (ADR-0006).

## Changes

| File | What it now does |
|---|---|
| `notes/domain/checklist_order.dart` | **new.** The note's own order and its one level of nesting, as arithmetic over a list of lines: the canonical order and the sorted one, lazily minted ranks, the family a line carries, positional parentage, orphans, what may indent, the units a drag moves among, and which rows the note has to draw |
| `notes/domain/checklist_view.dart` | `indentKey` and `orderKey` join the model; `setChecked` carries the family and re-sorts; `setIndent` is new; `moveLine` moves a family and re-ranks it; `uncheckAll` restores every place; `hide` drops both new attributes and moves nothing. All still one transaction each, and each still silent when it would change nothing |
| `note_editor/checked_section.dart` | **new.** The fold, held for the screen's lifetime and never written to the note, and the rebuild signal the wrapper needs |
| `note_editor/widgets/drawn_rows.dart` | **new.** The `N checked items` header and the copy of a parent — rows the note draws that the document does not hold, both refusing the editor's own gestures |
| `note_editor/note_editor_style.dart` | `dimCheckedLines` becomes `noteLineWrapper`: the header, the copy, the indent inset and the dim, listening to the node and to the section |
| `note_editor/widgets/note_line_gutter.dart` | a ticked line draws no handle and keeps its width; `indentStep` is one box column |
| `note_editor/widgets/note_checkbox.dart` | its width and its gap are public, because they are what one level of nesting measures |
| `note_editor/widgets/note_drag_handle.dart` | `Indent` and `Outdent` join `Move up` and `Move down`, each offered exactly when it can be taken, and a move is now by a whole family |
| `note_editor/line_reorder_drag.dart` | families instead of lines, the axis the first movement locks, and how far sideways a row follows the finger |
| `note_editor/line_reorder_controller.dart` | measures a family, feeds the axis its pointer, and applies either a move or a level |
| `note_editor/widgets/reordering_line.dart` | a line carried by the row above it draws nothing and keeps its slot; the sideways nudge is paint |
| `note_editor/note_editor_screen.dart` | owns the `CheckedSection` and hands it to the wrapper |

## Tests

```text
cd frontend && fvm dart format .     Formatted 296 files (0 changed)
cd frontend && fvm flutter analyze   No issues found!
cd frontend && fvm flutter test      +1625: All tests passed!
```

The baseline on the untouched tree was 1533 passing, so 92 of those are new.
Every grep in the done gate answers what it was meant to:
`TodoListBlockKeys` and `dimCheckedLines` are both absent from `frontend/lib`,
and the four the plan asks to be present are.

What the new ones prove, by file:

- `checklist_order_test.dart` — **new, 35 tests.** The sort, the lazily
  minted ranks (including one minted between a line and a *sunk* neighbour,
  and one replacing a rank no ordering could have written), the family, the
  parent read in the note's order rather than the document's, what may take
  a level, the units a drag moves among, and which rows the note draws
- `checklist_view_test.dart` — the sinking, the ticked order, the exact
  return on unticking, the cascade in both directions, one undo per command,
  a no-op writing nothing, the orphan repair after a delete, a family moved
  as one, a nested line reordered among its siblings, a drop refused at the
  ticked lines, and what hiding drops
- `line_reorder_drag_test.dart` — a family passed at its own height, the
  axis lock in both directions and its slop, how far sideways a row follows
  and what it snaps to, and the shifts summing to an unchanged note
- `note_line_reorder_test.dart` — a sideways drag on a real editor and the
  undo that takes it back, a drag that starts sideways never running down
  and the converse, a family carried with only its head row drawn, a drop
  that cannot cross into the ticked lines, and a ticked line with no handle
  whose box has not moved
- `note_editor_screen_test.dart` — the header and its count, singular and
  plural; the fold, and that it reaches neither the document nor a reopened
  note; a ticked child under a copy of its parent while the parent still
  stands unticked above; two children under one copy; a tap on either drawn
  row missing the line below; a tap still finding an unticked line over a
  fold; and a nested line inset gutter and words together

**Not run, and owed to a device.** The by-hand list in the plan is all
gesture and all still outstanding: the sideways drag reading as one level
rather than a nudge, the axis lock under a real finger, a collapse on a long
note across a scroll, and the reopen. `frontend/tool/golden_path_check.py`
does not cover checklists and was not changed.

## Documentation

- `frontend/doc/architecture/editor-screen.md` — a new section, *A ticked
  item sinks, and nests one level*, and three traps under it: **the caret's
  hit-test binary-searches the root's children**, **a heading and a quote do
  not render their children**, and **the rank after a line is not the rank
  of the line after it**. The two sections this made wrong are rewritten —
  the drag now moves a family and has an axis — and four more were amended:
  the mode's attributes are four not two, hiding drops the nesting and the
  order, the `blockWrapper` trap gains what a note-wide answer needs, and
  the `moveNode` trap gains why a chain of moves cannot be written in that
  space at all
- `frontend/doc/architecture/editor.md` — "there is no rank string" stopped
  being true, and the paragraph naming sinking and indentation as what was
  left now says how they were answered and why ADR-0015 is not in play
- `doc/prototype.md` — checkboxes move into *Built*. The drag bullet that
  sat under *Planned, not built yet* since `F009` shipped went with them:
  it is the same feature, and leaving it would have been a confidently wrong
  line about work this task finishes
- **No ADR.** Nothing here was settled with the user during execution that
  the plan had not already settled, and `D008` owns ADR-0007

## Follow-up

- **A device pass is owed**, and it is where the gesture actually lands. The
  list is in the plan's *Definition of done*
- **Two corners nobody has ruled on**, both left as the model answers them
  and both in `40-log.md`: a return pressed on a ticked line leaves the
  document unsorted until the next command, and unticking one child of a
  ticked parent leaves it inset with nothing above it
- **The title's `next` key can hand the caret to a folded line.**
  `_handOffToTheBody` asks the document for its last selectable, which is
  type-based and knows nothing about the fold. Out of this task's scope and
  worth a line in whichever task next touches that hand-off
- **`ChecklistOrder` is built per line per frame** by the wrapper. It is
  linear in a note's length and a note has tens of lines, so it was left
  alone; if a very long note ever reads slowly, memoising it on
  `CheckedSection` per transaction is the lever
