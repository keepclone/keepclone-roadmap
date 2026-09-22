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
end of an item was recorded by the core one position off, which put a
pasted line break's tail into the next item. That was core work, `B065`,
which has landed; this branch is rebased onto it.

A drag, a sideways release and a handle's semantic action name the view
their rows were drawn from, so another device's edit drawn under a
finger still down is refused and reconciled rather than moving the
wrong row. This device's own return does not move the view, so while a
return typed above has the rows out of step with the answer, no drag is
lifted and no semantic move is sent until the answer redraws them.

## Changes

```yaml
mobile/lib/notes/editor/:
  open_note_editor.dart:      the rows, their keystroke and key paths, the
                              ten checklist operations, the per-row
                              write-back and composing hold, the caret
                              the core answers, V7's anchor for the X
  checklist_fields.dart:      RowField and ChecklistFields — a controller
                              and a focus per row, re-keyed when a line
                              break moves rows down, looked up by the line
                              the answer named for drawing, retired and
                              disposed a change later, and a retired field
                              refused
  note_checklist_body.dart:   the rows in the answer's order, List item,
                              the checked section and its fold (reset when
                              it empties), the drag with the view it was
                              lifted in, the handle's semantic actions
  note_editor_screen.dart:    chooses the body; the menu beside the title
                              and the hide dialog; the title's next key
                              goes to the first row
  drag/checklist_drag.dart:   the drag as a value — gap, own gaps, rows
                              stepped aside, axis, the half-step snap —
                              and the gaps Move up / Move down drop into
  drag/dragging_row.dart:     the lifted row's paint, and the handle that
                              wins the pointer on touch, with Move up,
                              Move down, Indent and Outdent as semantic
                              actions, each only where it can be taken
  input/line_starts.dart:     a line's start in units and scalars, and a
                              body offset placed on its line
  input/note_text.dart:       textOfLine and runsOfLine
  input/scalar_offsets.dart:  a comment that named F114 now names what
                              uses it
  widgets/checklist_row.dart: a row (handle, box, field, X) with Keep's
                              16dp handle gap and the ticked dim over box
                              and words, the context row, List item
  widgets/checked_section.dart: the header, its count and chevron
  widgets/checklist_menu.dart:  the three entries, two absent until a tick
  widgets/delete_checked_items_dialog.dart: V1's three answers
  widgets/editor_bottom_bar.dart: the add sheet's Checkboxes row sends
                              ShowCheckboxes and is gone while boxes show
mobile/test/notes/editor/:
  note_checklist_body_test.dart: 52 widget tests over the screen
  checklist_editor_test.dart:    12 over OpenNoteEditor's rows
  drag/checklist_drag_test.dart: 22 over the drag value and the moves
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
cd mobile && fvm flutter test                                      All tests passed! (884 on `be89120`, F118's included; 704 at the first branch point)
cd mobile && fvm dart format --output=none --set-exit-if-changed . Formatted 131 files (0 changed)
cairn arch check 2>&1 | grep "mobile/" | wc -l                     0
grep -rn "\.text = " mobile/lib/notes/editor | wc -l               0
grep -rnE "\.sort\(|compareTo" mobile/lib/notes/editor | wc -l     0
grep -rniE "checked|indent" mobile/lib/notes/editor/input | wc -l  0
grep -rn "^import 'package:keepclone_core" mobile/lib | wc -l      1
git status --porcelain core mobile/packages frontend | wc -l       0
```

Every claim in the plan's list has a test that was seen red against the
line it guards — 29 mutations, and 18 more from the two review rounds, each
named with its test in `40-log.md`,
including the rows drawn in text order on a checklist whose order is
not its text's. No Rust was built; `fvm flutter test` ran with no core
library.

**By hand, for the maintainer, on a physical Android phone** — none ran
here. F115 has landed, so a second device is now possible too.

Run by the maintainer on 2026-09-23, build `d9e5509`.

| # | Check | Handset / keyboard | Verdict |
|---|---|---|---|
| 1 | A composing region opens in a row field; typing through it leaves the row and the core in agreement. Read back by leaving and reopening | Galaxy S23, Android 16 / SwiftKey | partly — SwiftKey's suggestions work and read back right, but no composing underline is drawn in a row (the title field shows one): `B042` |
| 2 | A return at a row's end makes a new row, keyboard up; a backspace at a row's start joins it into the row above. Read back | Galaxy S23, Android 16 / SwiftKey | pass — return keeps the keyboard up, backspace joins |
| 3 | An emoji from the keyboard's picker round-trips in a row; one backspace removes one grapheme | Galaxy S23, Android 16 / SwiftKey | pass |
| 4 | A drag reorders, a sideways drag nests one level, both still there after reopening | Galaxy S23, Android 16 / SwiftKey | pass — reorder and nesting survive close and reopen |
| 5 | Ticking sends the row to the checked section, unticking returns it; hiding answers the dialog and the text reads in the order on screen before the ticks | Galaxy S23, Android 16 / SwiftKey | pass — tick, untick, the hide dialog with Keep and Delete; no dialog when nothing is ticked |

## Documentation

Updated: `mobile/doc/architecture/editor.md` gained "Checklist mode"
with traps for the key-read return and backspace, the row index that
moves before the answer, the gesture naming the view it began in (and
waiting for the rows to be the answer's), the caret the
core answers, the drag measuring the row, the
retired row, and composition holding every row; its intro, the
`automatic` reason and "Where the rules are not" now cover the rows.
`mobile/doc/slices/editor/editor.md` and `meta.yml`, and the editor's
rows in `mobile/doc/architecture.md` (the tree and the index of
`editor.md`), describe the two bodies and checklist mode. Left alone:
`doc/toolbox.md` (no command added), `core/` docs (out of bounds), `mobile/doc/slices/README.md` (no
new slice, no new edge).

## Follow-up

```yaml
mobile, the # picker in a row:
  the label picker follows the body's one field only.
mobile, a drag near the edge:
  the note does not scroll under a drag, so a checklist longer than the
  screen cannot be reordered past it.
mobile, the last item cleared:
  the keyboard drops (V7 wanted it up); keeping it needs a field where
  List item stands.
mobile, a dragged family:
  the whole block lifts here; frontend/ folds it to its head row while
  it is dragged.
mobile, a nested row's last place:
  no Move down (and no drop) puts a nested row after its last sibling —
  the core's drag level rule offers no such gap; the sibling moves up.
```
