# Analysis

## What the checklist is today

- `ChecklistView` (`notes/domain/checklist_view.dart`) is the whole model:
  `checkboxes` on the document root, `checked` on a line, `lines` as every
  node carrying a delta, and the commands `show`, `hide`, `uncheckAll`,
  `deleteCheckedItems`, `setChecked`, `moveLine`. It holds no state and is
  built per frame from `EditorSession.editorState`.
- **Nothing nests.** Every line is a child of the document root, so
  `moveLine`'s `line.parent?.children` is the root's children and `F009`'s
  "among its own siblings" and "among the root's lines" are the same
  sentence today. That is the only reason the shipped drag is correct.
- **Nothing sinks.** `setChecked` writes one attribute and moves nothing.
- The gutter is `NoteLineGutter`: `NoteDragHandle` then `NoteCheckbox`, in
  the block's `actionTrailingBuilder` - the only slot drawn without a
  pointer over the line. A note that refuses edits draws no handle and keeps
  its width.
- `noteBlockComponentBuilders` (`note_editor_style.dart`) rebuilds the five
  text builders with the gutter, the struck style and the `_Reorderable`
  mixin that wraps every built block in `ReorderingLine`.
- `dimCheckedLines` is the `blockWrapper` and fades a ticked row. It
  **reaches top-level blocks only** - `PageBlockComponent` maps it over the
  page's own children - and it listens to the node itself, because the
  wrapper sits outside the block's own `Consumer<Node>`
  (`editor-screen.md`, "A `blockWrapper` is applied outside the block's own
  `Consumer`").
- The drag is three files: `LineReorderDrag` (the arithmetic), 
  `LineReorderController` (the session), `ReorderingLine` (what each line
  does about it). It runs **vertically only**, and `topLeftAt` is the single
  place that says so.

## What the editor will not let us do

Checked against `appflowy_editor` 6.2.0 on 2026-08-24, and it is what
decides the model:

- `EditorStateSelection.getNodeInOffset`
  (`editor_component/service/selection/shared.dart:31`) resolves a tap by
  **binary-searching the root's children**, with `compare: (index, rect) =>
  rect.bottom <= offset.dy`. It is correct only while a child's rect rises
  with its index. `getVisibleNodes` above it indexes `document.root.children`
  by the scroll list's own item range, with the same assumption.
- `SelectionServiceWidget` is constructed by `AppFlowyEditor` itself
  (`service/editor.dart:338`) and is not a constructor parameter. There is no
  seam to replace it through, and ADR-0006 keeps the editor.

**So the view order has to be the document order.** A rendering that sorts
ticked lines to the bottom of an unchanged document puts the caret in the
wrong line on every tap. Sinking is a move.

- `NestedBlockComponentStatefulWidgetMixin` is on paragraph, bulleted and
  numbered lists only: a heading and a quote **do not render their
  children**. Under the mode every line carries a box, headings included, so
  tree nesting would silently swallow a heading's children.
- `SelectionGestureInterceptor` *is* exported
  (`editor_component/service/selection_service.dart:133`), through
  `registerGestureInterceptor`. The packaged `IgnoreEditorSelectionGesture`
  that uses it is not exported, and is forty lines to restate.

## The model this task writes

```yaml
document root:
  checkboxes: true          # F008, unchanged
line (always a child of the root):
  checked: true | absent    # F008, unchanged
  indent:  1    | absent    # new. One level; absent is level 0
  order:   <rank string>    # new. The note's own line order, canonical
```

- **`indent` is an attribute, not node depth.** A ticked child leaves its
  parent and lands among the ticked lines, so it cannot be that parent's
  child in the tree. It is also what keeps a heading able to hold children.
- **Parentage is positional**: a line's parent is the nearest line before it
  *in canonical order* whose `indent` is absent. Nothing stores a parent, so
  no move has to maintain one.
- **`order` is the canonical order** and `rankBetween`
  (`core/util/rank_between.dart`, already the notes list's ordering) mints
  it. The document is kept sorted by `(checked ? 1 : 0, order)` - unticked
  before ticked, each group in canonical order.
- Both are inside `content_json`. No wire change, no schema change, nothing
  a blind server could read (ADR-0001, ADR-0011).

**ADR-0015 is not in play.** It settles the rank on a *note record* - a
column the server stores and orders by. A line's rank is an attribute inside
the document blob, and the only thing borrowed is the function that mints
one. The rebalance that ADR records as unbuilt is not owed here either: a
note has tens of lines, not thousands.

**Ranks are assigned lazily, never eagerly.** Until the first line is
ticked, document order *is* canonical order, so `show()` still writes one
attribute and an untouched note carries no ranks at all. The first command
that has to sort gives every rankless line one, in the same transaction.

**A rankless line's rank is `rankBetween(prev, next)`** where `prev` is the
rank of the nearest preceding *ranked* line in document order and `next` is
the smallest rank in the note strictly greater than `prev`. The second half
is not decoration: a line typed at the end of the unticked run has a ticked
line after it in the document whose rank may be lower, and `rankBetween`
refuses a pair in the wrong order. Several rankless lines in a row are
assigned left to right, each becoming the next one's `prev`.

## What a drag becomes

- **The unit is a group**: an unindented line plus the run of indented lines
  after it. An indented line is a group of one.
- **A vertical drag folds the group.** Keep draws the parent row alone under
  the finger and does not carry the children with it visibly, and the slot
  left behind is the whole group's height - which is also what keeps the
  note's extent, and its scroll, unchanged for the drag (`F009`).
- **A horizontal drag never involves a group.** A line with children cannot
  indent - that would make them level 2 - and an indented line has none. So
  the only line a sideways drag moves is a single row.
- **Targets are confined to the unticked run.** A ticked line has no handle,
  and an unticked line's drop cannot cross the first ticked line.

# Implementation Strategy

Five pieces, in dependency order: the ordering arithmetic, the domain
commands, the drawn rows, the wrapper, the drag.

**Do the domain first and prove it without a widget.** The sort, the rank
assignment, the group extents and the positional parentage are pure
functions over a list of lines, and they are where this task can be wrong in
ways a widget test would only show as a smudge.

**Rejected on the way:**

- *Sinking as a rendering order over an unchanged document.* It is the
  design the answers first suggest, and the caret hit-test refuses it: the
  binary search over the root's children assumes rects that rise with the
  index, and the selection service cannot be replaced from outside.
- *Nesting as node depth.* Free cascade and free "takes its children along",
  and it cannot express a ticked child that has left its parent - which is
  the behaviour this task was given. It also loses a heading's children.
- *A `DocumentRule` maintaining the invariant after every transaction.* It
  is the packaged hook and it applies a **second** transaction, so every tick
  would cost two undo steps and every keystroke a normalisation pass. The
  commands do their own sorting instead, in the transaction that caused it.
- *A parent reference per line.* Positional parentage answers the same
  question with no id to mint, no id to keep unique across a fork, and
  nothing to repair when a parent is deleted.
- *Replacing `PageBlockComponent` to inject the header and the duplicated
  parents as rows of the page.* It re-implements the scroll plumbing, and
  `getVisibleNodes` maps the scroll list's item indices onto
  `root.children` - extra items shift that window and degrade the caret.
  The drawn rows go **inside the wrapper of the line they head** instead, so
  the page's items and the root's children stay one to one.
- *A second `Opacity` for the collapsed section.* Collapsing removes rows;
  a ticked line's wrapper renders nothing while the section is collapsed.

# Files to Modify

| File | Why |
|---|---|
| `frontend/lib/notes/domain/checklist_order.dart` | **new.** The arithmetic, with no editor under it: canonical order, the sort key, rank assignment, group extents, positional parentage, and where a drop lands |
| `frontend/lib/notes/domain/checklist_view.dart` | the two new attributes; `setChecked` cascades and sorts; `setIndent`; `moveLine` moves a group; `hide` drops `indent` and `order` |
| `frontend/lib/notes/presentation/note_editor/checked_section.dart` | **new.** The screen-lived collapse, and the rebuild signal the wrapper needs |
| `frontend/lib/notes/presentation/note_editor/note_editor_style.dart` | the wrapper gains the indent inset, the drawn rows and the collapse; the builders take the section |
| `.../note_editor/widgets/drawn_rows.dart` | **new.** The `N checked items` header and the duplicated parent - rows the note draws that the document does not hold, both inert to the editor's own gestures |
| `.../note_editor/widgets/note_line_gutter.dart` | a ticked line draws no handle and keeps its width |
| `.../note_editor/widgets/note_drag_handle.dart` | the axis lock, and `Indent` / `Outdent` beside `Move up` / `Move down` |
| `.../note_editor/line_reorder_drag.dart` | groups instead of lines; the horizontal axis; targets confined to the unticked run |
| `.../note_editor/line_reorder_controller.dart` | measures a group, decides the axis, applies an indent or a move |
| `.../note_editor/widgets/reordering_line.dart` | a folded group: the parent lifts, its children draw nothing, the slot keeps the group's height |
| `.../note_editor/note_editor_screen.dart` | owns the `CheckedSection` for the screen's lifetime and passes it to the builders and the wrapper |
| `frontend/test/notes/checklist_order_test.dart` | **new.** The arithmetic |
| `frontend/test/notes/checklist_view_test.dart` | the cascade, the sinking, the un-tick return, indent and outdent, and what hiding drops |
| `frontend/test/notes/note_line_reorder_test.dart` | the axis lock, the folded group, the confined targets, the handle-less ticked line |
| `frontend/test/notes/line_reorder_drag_test.dart` | the group arithmetic and the horizontal axis |
| `frontend/test/notes/note_editor_screen_test.dart` | the section header, the collapse, and the duplicated parent on a real screen |
| `frontend/test/notes/note_editor_style_test.dart` | the indent inset, and which lines the drawn rows appear above |
| `frontend/doc/architecture/editor-screen.md` | the checklist and drag sections; the new traps |
| `frontend/doc/architecture/editor.md` | "there is no rank string" stops being true, and the paragraph naming this as what is left |
| `doc/prototype.md` | the checkbox bullet moves out of *Planned, not built yet* |

# Task Checklist

1. **`ChecklistOrder`** in `notes/domain/`, pure and taking a list of nodes:
   - the sort key `(checked, order)`, and the sorted order a document should
     be in;
   - rank assignment for rankless lines, by the rule in *The model this task
     writes*;
   - the group of a line - itself plus the run of indented lines after it in
     canonical order - and its extent;
   - the parent of an indented line: the nearest preceding unindented line
     in canonical order, or none;
   - whether a line may indent, and whether it may outdent;
   - where a drop at a given slot lands among the unticked groups.
   It is the file the rest of the task is checked against, so it takes an
   `Iterable<Node>` rather than an `EditorState`.
2. **`ChecklistView`** gains `indentKey`, `orderKey` and, over
   `ChecklistOrder`:
   - `setChecked` cascades from an unindented line to its whole group, in
     both directions, and re-sorts - **one transaction**, so one undo takes
     the tick and the move back together;
   - `setIndent(line, indent:)` refuses what `ChecklistOrder` refuses and
     writes nothing when it would change nothing;
   - `moveLine` moves a **group**, writes the moved line's new rank, and
     re-sorts;
   - `uncheckAll` raises every line back to its canonical place, and
     `deleteCheckedItems` re-sorts what is left - both still one
     transaction each;
   - `hide` drops `indent` and `order` alongside `checked`, and **leaves
     every line where it stands**;
   - **an indented line with nothing before it is outdented**, which is the
     one repair positional parentage needs: deleting the ticked lines can
     leave a child at the top of the note with no parent to belong to;
   - every command keeps the rules already there: a no-op writes nothing,
     and the caret keeps its line rather than its path.
3. **`CheckedSection`** in `note_editor/`: a `ChangeNotifier` owned by the
   screen, holding whether the section is collapsed and re-notifying on each
   transaction from `editorState.transactionStream`. It is the wrapper's
   rebuild signal - a tick changes what row the header belongs above, and
   the wrapper sits outside the block's own `Consumer<Node>`. It is
   **not written to the document**: collapsing does not sync, is not
   undoable, and does not survive reopening the note.
4. **`drawn_rows.dart`**: `CheckedSectionHeader` and `DuplicatedParentLine`.
   Both are drawn by the note and are not in the document, so both register
   a `SelectionGestureInterceptor` refusing a tap inside their own bounds -
   otherwise a tap on either puts the caret in the line below it. The
   duplicated parent carries an unchecked box and **no handle**, and answers
   no tap at all: the line it copies stands in the unticked list above,
   where it can be ticked, and one screen offering two controls for one
   action is worse than either.
5. **The wrapper** in `note_editor_style.dart`, replacing `dimCheckedLines`
   and keeping everything it does: for each line, in this order - the
   section header above it if it is the first ticked line; the duplicated
   parent above it if it is a ticked indented line whose parent is not
   already the row above; the indent inset; the dim. A ticked line under a
   collapsed section renders nothing, and its header still does.
6. **`NoteLineGutter`**: a ticked line reserves `NoteDragHandle.width` and
   draws nothing in it, exactly as a read-only note already does.
7. **The axis**, in `NoteDragHandle`, `LineReorderDrag` and
   `LineReorderController`: the first movement past the slop decides
   vertical or horizontal and locks it for the gesture. A horizontal drag
   moves the row sideways under the finger, clamped to one indent step, and
   snaps on release to whichever side of half a step it ended on; a line
   that cannot move in the direction dragged does not follow the finger.
8. **The group**, in the same three files: the dragged unit is a group, the
   lifted preview is its first row alone, its other rows draw nothing, the
   slot left behind is the group's full height, and the targets a drop can
   resolve to are the slots between the unticked groups.
9. **`NoteDragHandle`'s screen-reader actions** gain `Indent` and `Outdent`,
   each offered exactly when it can be taken, beside `Move up` and `Move
   down` - which now move by a group and stop at the ticked lines.
10. **Tests**, per the list below.
11. **Docs**: the three pages named in *Files to Modify*, and the traps
    below, in the `trap:` format `doc/architecture/traps/schema.yml`
    defines:
    - *The caret's hit-test binary-searches the root's children* - so a
      rendering order that is not the document order puts the caret in the
      wrong line, and the selection service cannot be replaced. Binds
      `checklist_view.dart` and `note_editor_style.dart`.
    - *A heading and a quote do not render their children* - only paragraph,
      bulleted and numbered lists carry
      `NestedBlockComponentStatefulWidgetMixin`. Binds
      `note_editor_style.dart`.
    - *`rankBetween` refuses a pair in the wrong order* - and the document
      order after a sink is not the canonical order, so the bound after a
      line is not the line after it. Binds `checklist_order.dart`.
    Update, rather than add to, the two sections in `editor-screen.md` that
    this task makes wrong: "A drag runs vertically only" and "A drag moves a
    line among its own siblings".

## What the tests must prove

```yaml
order (checklist_order_test.dart):
  - unticked lines sort before ticked ones, and each group by its rank
  - a rankless line lands between the lines it reads between, when the
    document order after a sink is not the canonical order
  - a run of rankless lines keeps the order it was typed in
  - the group of an unindented line is itself and the indented run after it
  - an indented line's parent is the nearest unindented line before it in
    canonical order, not in document order
  - the first line of a note may not indent, and a line with children may
    not
domain (checklist_view_test.dart):
  - ticking sinks the line below every unticked one
  - the ticked lines keep the note's own order among themselves, whatever
    order they were ticked in
  - un-ticking puts a line back in the exact place it held before
  - ticking a parent ticks every child, and the children stay under it
  - unticking a parent unticks every child, wherever they had got to
  - ticking a child sinks the child and leaves the parent standing
  - each of tick, un-tick, indent, outdent and move is one undo
  - a command that would change nothing writes no transaction
  - hiding drops the tick, the indent and the rank, and moves no line
  - unchecking everything puts every line back where it belongs
  - deleting the ticked lines leaves no indented line at the top of the note
  - showing a note whose lines were never ticked writes no ranks
  - indentation and order survive a round trip through `content_json`
widget:
  - the header appears with the first tick and says how many are ticked,
    singular and plural
  - collapsing hides every ticked line and every duplicated parent, and
    leaves the header
  - the collapse does not reach the document, and a reopened note is
    expanded
  - a ticked child is preceded by its parent drawn unchecked, and the same
    parent still stands in the unticked list
  - two ticked children of one parent are drawn under one copy of it
  - a tap on the header's row or on a duplicated parent does not move the
    caret
  - an indented line's whole row is inset - gutter and text together
  - a ticked line has no handle and its box has not moved
  - a horizontal drag indents a line, and one undo takes it back
  - a drag whose first movement is sideways never becomes a vertical one,
    and the converse
  - dragging a parent carries its children to the new place, and draws only
    the parent row while it is in the air
  - a drop cannot put an unticked line among the ticked ones
  - the caret keeps its line across a tick that moved it
drag arithmetic (line_reorder_drag_test.dart):
  - a group's slot is the group's height, and the lines it passes move by
    that much
  - the targets a pointer resolves to stop at the first ticked line
  - the lifted row keeps its column during a vertical drag, and follows the
    finger during a horizontal one, clamped to one step
```

# Boundaries

- **Do not touch the wire, the schema or the persistence funnel** -
  `NoteService.recordTransaction`, `EditorSession._onTransaction`,
  `documents`, the snapshot payload, `payload_format`. `indent` and `order`
  are attributes inside `content_json` and nothing else changes.
- **Do not replace `PageBlockComponent`, the selection service, or any other
  packaged service.** ADR-0006 keeps the editor, and `getVisibleNodes` maps
  the scroll list's item indices onto the root's children - a row inserted
  as a page item degrades the caret. The drawn rows go inside the wrapper of
  the line they head.
- **Do not introduce `todo_list`, and do not add a node type.**
  `grep -rn "TodoListBlockKeys" frontend/lib/` must still return nothing.
- **Do not make nesting node depth.** No line becomes a child of another
  node; every line stays a child of the document root.
- **Do not add a `DocumentRule`.** Normalisation belongs in the transaction
  that caused it, or one tick costs two undos.
- **Do not write the collapse into the document.** It is the screen's, for
  as long as the note is open.
- **Do not change what `F008` settled about rendering**: the box is
  additive, the stroke is a text decoration and the dim is the row's, the
  heading sizes are AppFlowy's own numbers, and `noteCharacterShortcutEvents`
  keeps the four bracket shortcuts out and the three list conversions held
  back. Nothing about how a line is *drawn* changes here except the inset,
  the drawn rows and the collapse.
- **Do not touch `TextMarkup`.** A block style change copies the node's
  attributes, so `indent` and `order` survive it as `checked` already does.
- **`F057` owns the card.** `documentPlainTextPreview` and `NoteCard` stay as
  they are: a checklist's card shows its lines as text, in document order.
- **`F062` owns the list markers**, and `F017` the import. Neither is
  edited here. A Takeout archive's `listContent` turned out to be flat, so
  `F017` has no stake in this indentation - saying so in `F017` is a
  `task-update` and not this task's to write.
- **`D008` owns ADR-0007.** Do not edit the ADR - record the mechanics in
  `editor-screen.md`, which is where `F008` and `F009` put theirs.
- **Do not add a dependency.** Everything used here is in
  `appflowy_editor` 6.2.0, Material, and `core/util/rank_between.dart`.

# Definition of done

```sh
cd frontend && fvm dart format .
cd frontend && fvm flutter analyze                       # no issues
cd frontend && fvm flutter test                          # all green
grep -rn "TodoListBlockKeys" frontend/lib/               # returns nothing
grep -n "indentKey\|orderKey" frontend/lib/notes/domain/checklist_view.dart
                                                         # both attributes are named in the model
grep -n "rankBetween" frontend/lib/notes/domain/checklist_order.dart
                                                         # the canonical order reuses the shared rank
grep -n "class CheckedSectionHeader\|class DuplicatedParentLine" \
  frontend/lib/notes/presentation/note_editor/widgets/drawn_rows.dart
                                                         # both drawn rows, in one file
grep -n "registerGestureInterceptor" \
  frontend/lib/notes/presentation/note_editor/widgets/drawn_rows.dart
                                                         # and both inert to the editor's own gestures
ls frontend/test/notes/checklist_order_test.dart         # the arithmetic has its own test
grep -rn "dimCheckedLines" frontend/lib/                 # gone: the wrapper does more than dim now
```

By hand on a device, because most of the rest is a gesture:

- indent a line by dragging its handle right; the whole row moves, gutter
  and text together, and the step reads as one level rather than a nudge
- drag the same handle down: the sideways meaning does not fire, and the
  reverse
- indent a line, tick its parent: both sink together and stay in order
- tick one child of an unticked parent: it sinks, the parent is drawn above
  it in the section, and the parent is still up in the list
- tick three lines out of order and read the section: they are in the note's
  own order, not the order they were ticked in
- untick the middle one: it goes back exactly where it was
- collapse the section on a long note, scroll, expand it again
- hide the boxes: the indents go, and every line stays where it stood
- reopen the note: the indents and the order are there, and the section is
  expanded

# Risks

| Risk | What would show it |
|---|---|
| The wrapper is outside the block's `Consumer<Node>`, so a header or a duplicated parent is right on first paint and stale afterwards | the widget test that ticks a second line and reads the header's count in the same pump. Levers: the `CheckedSection` notifier, then `EditorState.reload()` |
| The sort's `moveNode`s are transformed against each other and the document ends up in an order nobody asked for | the domain tests that tick out of order and read the whole document back |
| A rank assigned from a document order that is not the canonical order lands on the wrong side of a ticked line | the order test that assigns a rank with a sunk line in the document between the neighbours |
| Collapsing gives a ticked line a zero-height rect and the caret's binary search stops being monotonic | the widget test that collapses a section and taps into an unticked line above and below it |
| The axis lock decides too early and a slow diagonal grab comes out as the wrong gesture | the widget test that drags one slop's worth in each axis in turn |
| A folded group leaves the note's extent changed, so the scroll jumps mid-drag | the drag test that asserts the shifts sum to a note of unchanged extent, which `F009` already pins for a single line |
| `hide` leaving lines where they sank makes a note read as reordered by an act the user thinks of as cosmetic | the by-hand pass; it is the behaviour the user chose on 2026-08-24, and the criterion says so |
