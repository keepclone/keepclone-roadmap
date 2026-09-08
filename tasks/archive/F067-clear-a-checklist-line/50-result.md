# Result — F067

## Commit

```
feat(editor): take a checklist item away, and put one back

A checklist line the caret is in carries a cross at the note's right
edge that removes it and everything nested under it -- the run a tick
already carries, so a parent takes a child that has sunk into the
checked section with it, and one undo puts the family back whole.
Removing an item used to mean holding backspace until the line joined
the one above, which merges on a line with children and never ends on
a wrapped one.

A `+ List item` row now stands after the last unticked line, above the
checked section, the way Google Keep's does. It is drawn and never a
node, so nothing about it reaches content_json, sync or undo.

That makes one invariant narrower rather than gone: a note keeps at
least one line unless it is showing its checkboxes. With the boxes on
the row is somewhere to type from, so clearing the last item and
deleting the ticked ones may both leave a note with no line at all;
turning the boxes off with the ticked items still leaves one, because
that command has no row afterwards.

Closes F067
```

## Summary

Two controls and two domain commands, drawn from the places the note's
other checklist chrome already comes from.

```yaml
domain:
  ChecklistView.clear(line):  groupOf, outdent the orphans left behind,
                              delete, re-sort, place the caret -- one
                              transaction, the shape deleteCheckedItems has
  ChecklistView.addItem():    an empty unticked line at the end of the
                              unticked run, and the caret in it
  ChecklistView._delete:      the guard narrowed. It takes the run being
                              deleted and whether the note will be showing
                              its boxes afterwards; `hide` is the one caller
                              that still keeps a line

presentation:
  NoteLineClear:  the reserved column at the note's right edge, and the
                  cross on the one line the selection is confined to. The
                  only place in the editor's chrome that reads the selection
  AddListItemRow: the third row the document does not hold, beside the
                  section header and the drawn parent
  _NoteLine:      five slots instead of three, the two new ones the row's
                  two wrapper cases
  _NoteFooter:    the row's third case -- a note with no line has no wrapper
```

Where a reviewer should look first: `_delete`'s narrowed guard and its two
callers, and `_NoteEditorScreenState._addAChecklistLine`, which repairs a
caret the editor's own footer drops.

## Changes

```yaml
frontend/lib/notes/domain/checklist_view.dart:
  - clear(line), and the caret rule it lands on
  - addItem(), which writes no rank and lets the order mint one
  - _delete now takes `showingAfterwards`; hide passes false, the two
    commands that leave the boxes on pass true
  - _anEmptyLine(), the one place an empty line is made
  - _whereTheCaretLands / _putTheCaretOn, held by node and not by path

frontend/lib/notes/presentation/note_editor/widgets/note_line_clear.dart:
  - new. The reserved column, the cross on the focused line, its name and
    its tap. A note that refuses edits keeps the column and draws nothing

frontend/lib/notes/presentation/note_editor/widgets/drawn_rows.dart:
  - AddListItemRow, in the same InertToTheEditor wrapper the other two rows
    use, stating its own 48dp row so the whole of it is pressable

frontend/lib/notes/presentation/note_editor/note_editor_style.dart:
  - _rowsAround: the cross inside the line's row, the + row's two wrapper
    cases, and the collapsed-section early return replaced by a flag so the
    row survives a folded all-ticked note
  - the wrapper's shape: `NoteLineRow` now holds the header, the copy and
    the line, and the + row stands beside it. That row is the slot a drag
    measures, and the + row follows an unticked line -- the two rows already
    inside it head a ticked one, which no drag measures

frontend/lib/notes/presentation/note_editor/note_editor_screen.dart:
  - _NoteFooter: the + row where the note holds no line, above the labels
  - _addAChecklistLine: puts the caret back after the frame the footer
    drops it in

frontend/lib/core/theme/app_theme.dart:
  - noteLineClear, the same step below the text the gutter's controls take

frontend/doc/architecture/editor-screen.md:
  - a section on what a clear removes, where the cross sits and which line
    shows it, and where the + row is drawn
  - the narrowed invariant, with the three commands and what each leaves
  - a trap: a touch in the editor's footer drops the note's caret
  - corrected the sentence that said a delete always leaves a line behind

frontend/test/notes/checklist_view_test.dart:
  - clear, addItem, the caret rules, and each guard case (+16)
frontend/test/notes/note_editor_screen_test.dart:
  - both controls through the real editor, one per acceptance criterion
    (+16); three helpers hoisted so two subgroups share them
frontend/test/notes/button_names_test.dart:
  - a checklist case, because the editor case walks a note with no boxes
```

## Tests

```yaml
cd frontend && fvm dart format .:   clean
cd frontend && fvm flutter analyze: No issues found
cd frontend && fvm flutter test:    All tests passed (1886, +35)
grep gate:
  class AddListItemRow in drawn_rows.dart:      1
  files naming AddListItemRow:                  exactly the three named
  paragraphNode() in checklist_view.dart:       1
  selectionNotifier under note_editor/:         note_line_clear.dart is in
                                                the list, note_editor_style
                                                .dart is not
```

The baseline is in `40-log.md`: the checkout needed
`fvm dart run build_runner build` before analyze was clean, because
`lib/_gen` is ignored and was not present. Nothing about that entered the
diff.

Not run, and not this task's to run: `tool/golden_path_check.py`,
`fvm flutter test test_live/`, and the backend suite — none of them is
touched by a change confined to the editor's own widgets and one domain
class.

Checked by hand: nothing. Every acceptance criterion is driven through the
real editor by a widget test, including the ones about where the row sits,
which are asserted as rectangles.

## Documentation

```yaml
updated:
  frontend/doc/architecture/editor-screen.md: the new section, the narrowed
    invariant, the footer trap, and the corrected sentence about a delete
    always leaving a line

deliberately left alone:
  doc/adr/: nothing was settled here that outlives the task. The clear takes
    the run ADR-0007's model already defines, and the invariant it narrows
    was a sentence in an architecture page rather than a decision
  frontend/doc/architecture/notes-list.md and note_preview.dart: a note with
    no line already previews as nothing
  doc/toolbox.md: no command was added or changed
```

## Follow-up

```yaml
- The cross's tap target is 36 x 24, which is the same target the checkbox
  and the drag handle have carried since they were built and below
  Material's 48. The row gives all three vertical air and none of them
  horizontal. Worth one pass over the three together rather than one of
  them alone.
- Keep dims the `+ List item` row's words and its glyph to the same step;
  this draws both at `onSurfaceVariant` without a figure measured off a
  frame the way the gutter's columns were. A by-hand pass against Keep
  would settle it.
- A checklist line still has no way to be cleared from the keyboard. Keep
  has none either, so nothing is owed -- but the semantics action a screen
  reader gets is a button and not a custom action beside the handle's four.
```
