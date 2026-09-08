# Plan — F067

# Analysis

What is already there, and what it gives this task.

```yaml
domain:
  frontend/lib/notes/domain/checklist_order.dart:
    groupOf:      "[line] and every line nested under it, in canonical
                   order" - exactly what a clear removes. An indented line
                   returns itself alone
    orphansIn:    the repair that keeps a command from leaving a nested
                   line under nothing
    canonical:    the note's own order, which is where the caret's
                   successor is read
  frontend/lib/notes/domain/checklist_view.dart:
    _delete:      deletes a run of nodes, and inserts one paragraph first
                  when `lines.every(isChecked)` - the guard that keeps a
                  note from being emptied. Hardcoded to isChecked, so it
                  answers only its two current callers
    deleteCheckedItems: outdents orphans, deletes, re-sorts. The shape a
                  clear follows
    hide:         turns the mode off and, with deleteCheckedItems, deletes
                  in the same transaction - the caller whose guard stays
    _applyKeepingTheCaret / _CaretOnItsLine: holds the caret by its nodes
                  across a move, and gives up when the node was deleted
  frontend/lib/notes/domain/editor_session.dart:74:
    "Document.blank() has zero nodes and there is nowhere for a cursor to
     go, making a brand new note untappable/uneditable" - a zero-node
     document renders; it is only untappable. That is the state the + row
     answers, and it is not a crash

presentation:
  note_editor_style.dart:
    _NoteLine._rowsAround: the wrapper around every top-level line, and the
                  three slots it draws - the checked-section header, the
                  duplicated parent, the line. This is where a fourth slot
                  goes
    _inARow:      the ConstrainedBox+Align that gives a boxed line its
                  48dp row. The X joins the block inside this
    _lineTakesABox: showsCheckboxes(node) && node.delta != null
  widgets/drawn_rows.dart:
    CheckedSectionHeader, DuplicatedParentLine: rows the document does not
                  hold, both wrapped in InertToTheEditor so a tap in them
                  does not fall through to the selection service and land
                  the caret in whatever line is underneath
  widgets/note_line_gutter.dart:
    the precedent for reserving a column: a line that may not be dragged
    still holds the handle's width, so no box shifts sideways
  widgets/markup_toolbar.dart:105:
    editorState.selectionNotifier is what a control rebuilds on. There is
    no focused-line notion anywhere; this is the only signal
  note_editor_screen.dart:303:
    the editor sits in EdgeInsets.symmetric(horizontal: 16). That inset is
    the note's right edge the X is placed against
  note_editor_screen.dart:241:
    readOnly = frozen || trashed, and editorState.editable is !readOnly

not there:
  - any notion of a focused line
  - any add-item control
  - any string catalogue; every label in this screen is an English literal
    (F024 is v4)
```

# Implementation Strategy

Two controls, one domain command each, drawn from the same two places.

**The X is part of the line's row, not of the gutter.** The gutter rides
in the block's `actionTrailingBuilder`, which is a leading slot; nothing
there can reach the right edge. `_inARow(block)` already owns the whole
row, so the X goes in a `Row` beside an `Expanded` block inside it. The
column is a fixed width on every boxed line, and only the focused line
puts a glyph in it — the same stance `NoteLineGutter` takes for the handle.

**Focus is read from `selectionNotifier`, per line, in the X's own
subtree.** A `ListenableBuilder` around the X slot alone, not around
`_NoteLine`: `_NoteLine` already rebuilds on the node and the section, and
adding the selection there would repaint every header, copy and inset on
every caret move. The rule is `selection.start.path == selection.end.path
&& path == node.path`.

**The + row is a drawn row, and rides the wrapper in two cases plus the
screen in a third.** The page maps scroll items onto the document root's
children one for one, so a row inserted among them degrades the caret
(`widgets/drawn_rows.dart`); it has to ride inside a line's wrapper like
the section header does. The three cases:

```yaml
after_the_last_unticked_line: a fourth slot in _rowsAround, below the block
above_the_checked_header:     when the note has no unticked line at all,
                              drawn before the header slot of the line that
                              heads the checked section
no_line_at_all:               no wrapper exists, so note_editor_screen
                              draws it under the editor. showsCheckboxes
                              still answers - the attribute is on the root
                              and survives an empty root
```

**The invariant narrows rather than goes.** `_delete` keeps its guard and
stops hardcoding `isChecked`: it takes the run it is deleting, and inserts
the paragraph when that run is every line the note has **and** the note
will not be showing checkboxes once the transaction lands. `hide` passes
that it is turning the mode off; `deleteCheckedItems` and the clear do
not, so both may empty the note.

Shapes rejected:

```yaml
x_in_the_gutter:
  why_not: the gutter is a leading slot; there is no trailing one that is
    drawn unconditionally
x_drawn_only_when_focused_with_no_reserved_column:
  why_not: the focused line's text narrows by the column's width, so every
    caret move re-wraps a line
selection_listened_to_in__NoteLine:
  why_not: repaints every drawn row on the note on every caret move
plus_row_as_a_document_node:
  why_not: it would be in content_json, sync, and be deletable by its own X
plus_row_below_the_editor_always:
  why_not: one code path, but it lands below the checked section instead of
    above it, which is not where Keep puts it
```

# Files to Modify

```yaml
frontend/lib/notes/domain/checklist_view.dart:
  - add clear(Node line): groupOf, outdent the orphans left behind, delete,
    re-sort the survivors, place the caret
  - add addItem(): append an empty unticked line at the end of the unticked
    run with a minted rank, and put the caret in it
  - narrow _delete's guard as above, and give hide the flag that keeps it

frontend/lib/notes/presentation/note_editor/widgets/note_line_clear.dart:
  - new. The X: its reserved column, its glyph on the focused line, its
    Semantics name, its tap. Read-only draws nothing

frontend/lib/notes/presentation/note_editor/widgets/drawn_rows.dart:
  - add the + List item row, beside the other two rows the document does
    not hold, in the same InertToTheEditor wrapper

frontend/lib/notes/presentation/note_editor/note_editor_style.dart:
  - _rowsAround: the X inside _inARow, and the + row's two wrapper cases

frontend/lib/notes/presentation/note_editor/note_editor_screen.dart:
  - the + row under the editor when the document holds no line

frontend/doc/architecture/editor-screen.md:
  - what a clear removes and why it is the run a tick carries
  - the narrowed invariant: a note keeps a line unless it shows checkboxes
  - where the + row is drawn, and why it is not a page item

frontend/test/notes/checklist_view_test.dart:
  - clear, addItem, and each guard case
frontend/test/notes/note_editor_screen_test.dart:
  - the controls through the real editor
```

# Task Checklist

1. Establish the baseline: run the done gate's greps and the test suite
   before the first edit, and record what they say.
2. **Prove the empty document first.** A checklist note whose root has no
   children renders, does not throw, and round-trips through
   `content_json`. If it does not, take the fallback in Risks and say so
   in `40-log.md` before going further.
3. `ChecklistView.clear(line)` and its caret rule, with unit tests.
4. `_delete`'s guard narrowed, `hide` still holding a line, and
   `deleteCheckedItems` now able to empty a showing note — the two
   existing callers' behaviour asserted either way.
5. `ChecklistView.addItem()` and its caret rule, with unit tests.
6. The X widget and its place in `_rowsAround`, reserved column and all.
7. The + row widget and its two wrapper cases.
8. The + row's screen case, for a note with no line.
9. Widget tests through the real editor for every acceptance criterion.
10. `frontend/doc/architecture/editor-screen.md`, in this pass.
11. The done gate.

# Boundaries

```yaml
- hide(deleteCheckedItems: true) must still leave the note one empty line.
  It turns the mode off in the same transaction, so a zero-line note there
  has no + row and no way to type - this is the one caller whose guard
  stays.
- The + row is never a node of the document. Nothing about it may reach
  content_json, sync or undo.
- No row may be inserted among the page's own items. The editor maps the
  scroll list's indices onto the document root's children one for one; a
  row there degrades the caret (widgets/drawn_rows.dart).
- Do not put the selection listener on _NoteLine or on noteLineWrapper. It
  goes around the X slot only.
- Do not touch setChecked, moveLine, dragUnitsFor, _sortInto, _rerank or
  ChecklistOrder. groupOf and orphansIn are used as they stand.
- Do not touch EditorSession.open's seeding of Document.blank() - a new
  note still opens with one paragraph, whatever the mode.
- Do not change NoteCheckbox.width, NoteDragHandle.width or
  NoteLineGutter.indentStep; the X takes its own column at the other end
  of the row.
- Do not touch the app bar's actionsPadding or any control's fill - that
  is B025 and it must stay separately reviewable.
- Do not introduce a string catalogue or any i18n. Labels are English
  literals, as every other one on this screen is (F024 is v4).
- Do not touch the notes-list preview or note_preview.dart. A note with no
  line already previews as nothing.
- Do not change what an empty note means to F006's discard-on-back.
```

# Definition of done

```sh
cd frontend && fvm dart format .
cd frontend && fvm flutter analyze     # no issues
cd frontend && fvm flutter test        # all green

# the + row is declared with the rows the document does not hold
grep -c "class AddListItemRow" \
  lib/notes/presentation/note_editor/widgets/drawn_rows.dart   # 1

# it is drawn from the wrapper and from the screen, and nowhere else
grep -rl "AddListItemRow" lib/ --include=*.dart | sort
# exactly these three:
#   .../note_editor/note_editor_screen.dart
#   .../note_editor/note_editor_style.dart
#   .../note_editor/widgets/drawn_rows.dart

# the empty-note guard was narrowed, not copied
grep -c "paragraphNode()" lib/notes/domain/checklist_view.dart # 1

# the selection is read in the X's own file and nowhere else in the
# editor's chrome
grep -rl "selectionNotifier" lib/notes/presentation/note_editor/ | sort
# note_line_clear.dart is in this list; note_editor_style.dart is not
```

The accessible-name guard in `test/notes/button_names_test.dart` walks
what the editor screen publishes, so both new controls are covered by it
without a line being added there; it failing is the check that they carry
names.

# Risks

```yaml
- risk: AppFlowyEditor does not survive a root with no children, despite
    EditorSession's comment saying a blank document is untappable rather
    than broken
  shows_as: a throw or an unusable editor in step 2
  answer: keep _delete's guard as it is, ship the X and the + row against
    a note that always holds a line, record what AppFlowy did in
    40-log.md and in editor-screen.md, and leave the zero-line note to a
    follow-up task. Decided with the maintainer, 2026-09-08

- risk: the X's tap falls through to the selection service and moves the
    caret into whatever line is underneath before the clear runs
  shows_as: the caret lands on a surviving line rather than where the
    clear put it, or the keyboard opens on a read-only note
  answer: the same stance the drawn rows take - opaque, and the gesture
    goes no further

- risk: every line rebuilding its X slot on every caret move is visible on
    a long note
  shows_as: a frame drop while typing in a note of many lines
  answer: the slot is a leaf; if it is not enough, the selection is read
    once above the page and handed down as a single Node?

- risk: the all-ticked case draws the + row and the checked-section header
    from the same wrapper, in the wrong order or twice
  shows_as: the row below the header, or two rows
  answer: an acceptance criterion of its own, driven through the editor

- risk: clearing a parent whose ticked child sits in the checked section
    leaves the section header counting a line that is gone
  shows_as: "1 checked item" over an empty section
  answer: the header reads order.ticked.length off the surviving lines, so
    an assertion on the header after a clear settles it
```
