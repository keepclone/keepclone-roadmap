# Result

## Commit

```text
feat(editor): give a note its checklist: a field per row, the box,
the drag, the checked section and the menu

With the boxes shown the editor drew nothing a person could tick: the
body was one field in text order, and the rows the core answers since
F122 were read by no screen.

Now the body is drawn from the answer. Each unchecked row, then each
checked one, is a field of its own over the body's input layer, its
line's start added; the greyed parent is drawn where the answer puts
it; the box, "List item", the X, the menu, the drag and the sideways
indent are one core operation each, and the note is read back after
it. A return and a backspace at a row's start are read from the key,
because a field with nothing to delete reports no value. Where the
caret goes after a return, a join or a new item is the core's answer;
nothing under the editor sorts, ranks or decides what a tick carries.

Closes F114
```

## Summary

`NoteEditorScreen` draws `NoteBodyField` while `Note.showsCheckboxes` is
false and `NoteChecklistBody` while it is true; the scaffold, the bars
and the title are shared. `OpenNoteEditor` gained `rows` (a controller
and a focus node per drawn row, keyed by line), the rows' keystroke path,
and the ten checklist operations, each one `Edit` followed by a
read-back. Where to look first: `_acceptRow`, `_splitRow` and `_joinRow`
in `open_note_editor.dart` (how a row's index stays true before the core
answers), and `_showRows` / `_placeCaret` (how the answer and its caret
are drawn).

Two facts the plan did not have shaped it: the core already answers the
caret on `Reply.edited` for a return, a join and `AppendItem`, so the
focus follows the core rather than a Dart rule; and a return at the very
end of an item is counted by the core as a change the shell did not
make, which leaves a one-round-trip window (trap on `editor.md`,
follow-up below).

## Changes

```yaml
mobile/lib/notes/editor/:
  open_note_editor.dart:      the rows, their keystroke and key paths, the
                              ten checklist operations, the per-row
                              write-back and composing hold, the caret
                              the core answers, V7's anchor for the X
  checklist_fields.dart:      RowField and ChecklistFields — a controller
                              and a focus per row, re-keyed when a line
                              break moves rows down, retired and disposed
                              a change later
  note_checklist_body.dart:   the rows in the answer's order, List item,
                              the checked section and its fold, the drag
  note_editor_screen.dart:    chooses the body; the menu beside the title
                              and the hide dialog; the title's next key
                              goes to the first row
  drag/checklist_drag.dart:   the drag as a value — gap, own gaps, rows
                              stepped aside, axis, one sideways step
  drag/dragging_row.dart:     the lifted row's paint, and the handle that
                              wins the pointer on touch, with Indent and
                              Outdent as semantic actions
  input/line_starts.dart:     a line's start in units and scalars, and a
                              body offset placed on its line
  input/note_text.dart:       textOfLine and runsOfLine
  input/scalar_offsets.dart:  a comment that named F114 now names what
                              uses it
  widgets/checklist_row.dart: a row (handle, box, field, X), the context
                              row, List item
  widgets/checked_section.dart: the header, its count and chevron
  widgets/checklist_menu.dart:  the three entries, two absent until a tick
  widgets/delete_checked_items_dialog.dart: V1's three answers
  widgets/editor_bottom_bar.dart: the add sheet's Checkboxes row sends
                              ShowCheckboxes and is gone while boxes show
mobile/test/notes/editor/:
  note_checklist_body_test.dart: 42 widget tests over the screen
  checklist_editor_test.dart:    8 over OpenNoteEditor's rows
  drag/checklist_drag_test.dart: 18 over the drag value
  input/line_starts_test.dart:   10 over the line starts
  note_fixture.dart:             checklistOf, rowOf, checked/indented lines
mobile/doc/:
  architecture/editor.md:     Checklist mode, and seven trap blocks
  slices/editor/editor.md, slices/editor/meta.yml, architecture.md:
                              the tree and the one-line descriptions
```

## Tests

```text
cd mobile && fvm flutter analyze                                   No issues found!
cd mobile && fvm flutter test                                      All tests passed! (782; 704 at the branch point)
cd mobile && fvm dart format --output=none --set-exit-if-changed . Formatted 131 files (0 changed)
cairn arch check 2>&1 | grep "mobile/" | wc -l                     0
grep -rn "\.text = " mobile/lib/notes/editor | wc -l               0
grep -rnE "\.sort\(|compareTo" mobile/lib/notes/editor | wc -l     0
grep -rniE "checked|indent" mobile/lib/notes/editor/input | wc -l  0
grep -rn "^import 'package:keepclone_core" mobile/lib | wc -l      1
git status --porcelain core mobile/packages frontend | wc -l       0
```

Every claim in the plan's list has a test that was seen red against the
line it guards — 29 mutations, each named with its test in `40-log.md`,
including the rows drawn in text order on a checklist whose order is
not its text's. No Rust was built; `fvm flutter test` ran with no core
library.

**By hand, for the maintainer, on a physical Android phone** — none ran
here. F115 has landed, so a second device is now possible too.

| # | Check | Handset / keyboard | Verdict |
|---|---|---|---|
| 1 | A composing region opens in a row field; typing through it leaves the row and the core in agreement. Read back by leaving and reopening | | |
| 2 | A return at a row's end makes a new row, keyboard up; a backspace at a row's start joins it into the row above. Read back | | |
| 3 | An emoji from the keyboard's picker round-trips in a row; one backspace removes one grapheme | | |
| 4 | A drag reorders, a sideways drag nests one level, both still there after reopening | | |
| 5 | Ticking sends the row to the checked section, unticking returns it; hiding answers the dialog and the text reads in the order on screen before the ticks | | |

## Documentation

Updated: `mobile/doc/architecture/editor.md` gained "Checklist mode"
with traps for the key-read return and backspace, the row index that
moves before the answer, the end-of-item return the core counts as
unseen, the caret the core answers, the drag measuring the row, the
retired row, and composition holding every row; its intro, the
`automatic` reason and "Where the rules are not" now cover the rows.
`mobile/doc/slices/editor/editor.md` and `meta.yml`, and the editor's row
in `mobile/doc/architecture.md`, describe the two bodies. Left alone:
`doc/toolbox.md` (no command added), `core/` docs (out of bounds — the
end-of-item finding is a follow-up), `mobile/doc/slices/README.md` (no
new slice, no new edge).

## Follow-up

```yaml
core, the end-of-item return:
  SplitLine at the very end of an item with the boxes shown writes its
  \n one past `at`, and view_log.rs's `matches` compares positions, so
  the split is counted as unseen. The shell has drawn it at `at`, so a
  character typed in a row below the split before the read-back lands
  one scalar late. One round trip wide; the core's to close.
mobile, the # picker in a row:
  the label picker follows the body's one field only.
mobile, a drag near the edge:
  the note does not scroll under a drag, so a checklist longer than the
  screen cannot be reordered past it.
mobile, the last item cleared:
  the keyboard drops (V7 wanted it up); keeping it needs a field where
  List item stands.
```
