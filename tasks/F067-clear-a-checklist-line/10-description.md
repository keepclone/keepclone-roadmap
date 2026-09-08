# Clear a checklist line, and add one from the list's own row

# Abstract

A checklist line with the caret in it gets an `×` at the note's right edge
that removes the line and everything nested under it. A `+ List item` row
at the end of the unticked run puts a new one back — and is all a note
cleared to nothing keeps.

# Context

Removing one item from a checklist today means putting the caret at the end
of its text and holding backspace until the line joins the one above.
That is the general text gesture, and it is wrong for a list of items: on a
line with children it merges rather than removes, and on a wrapped line it
is a long hold with no way to see when it is done.

Keep answers with a per-line control. In the reference screenshot the line
with the caret in it carries an `×` at the far right of the row, on the
note's own right edge, and no other line carries one. Tapping it takes the
item away.

What "the item" is has already been decided here. `ChecklistOrder.groupOf`
is "[line] and every line nested under it, in canonical order", and its doc
comment says what that means: "what a tick carries with it: checking a
parent checks its children, and unchecking it unchecks them, wherever they
have got to". A child that has been ticked has sunk into the checked
section, and it is still the parent's child — so clearing the parent takes
it too. One level is all there is, so a nested line clears alone.

The pieces are in place. `ChecklistView._delete` already removes a run of
lines in one transaction, `deleteCheckedItems` already uses it, and
`orphans` is the repair that keeps a command from leaving a nested line
under nothing. A deletion is an ordinary document transaction, so the
strip's undo covers it without anything being added.

**The last line is where this stops being one control.** Keep renders
nothing at all when a checklist is emptied — the note keeps only its
always-visible `+ Listeneintrag` row, which sits after the unticked items
and before the checked section. This app has no such row, and today
`_delete` guards against emptying the note by inserting a paragraph. So
clearing the last line honestly requires the row, and the row is in this
task rather than after it (decided with the maintainer, 2026-09-08).

That makes one invariant narrower rather than gone: **a note keeps at
least one line unless it is showing its checkboxes.** With the boxes on
there is somewhere to type from — the row — so zero lines is a legal
state. With them off there is not, so `hide(deleteCheckedItems: true)`
keeps the guard it has.

A zero-node document is already a state this code knows:
`EditorSession.open` seeds one paragraph into `Document.blank()` precisely
because a document with no nodes has "nowhere for a cursor to go, making a
brand new note untappable/uneditable". Untappable is the thing the row
answers, and it is not a crash.

# Goal

**A checklist item can be taken away as an item, in one tap, with its
children — and put back from a row that is always there.**

The line the caret is in carries an `×` at the end of its row, and only
that line does. Tapping it removes that line and every line nested under
it — ticked and unticked, wherever the ticked ones have got to — in one
transaction, which the strip's undo puts back whole. No line is left
nested under nothing.

Between the unticked items and the checked section stands a `+ List item`
row. It is drawn, never a node of the document. Tapping it appends an
empty unticked line and puts the caret in it. When the note has been
cleared to nothing, it is the only thing left.

Both are controls on the note's content, so they obey the same rules the
rest of them do: absent on a note this device may not write and on a note
in the trash, absent when the note is not showing its checkboxes, and
carrying an accessible name rather than only a tooltip.

# Decisions

```yaml
which_line_shows_the_x:
  answer: the line the selection is confined to - start.path == end.path -
    so a caret and a word selected inside one line both show it, and a
    selection crossing two lines shows none anywhere
  why: Keep's items are separate text fields and a selection cannot leave
    one; this is the nearest rule over a single document

where_the_x_sits:
  answer: at the right edge of the editor's own 16dp content column, and
    every boxed line reserves the width whether or not it draws the glyph
  why: no reflow as the caret moves, and the same stance NoteLineGutter
    already takes for the drag handle. Independent of B025, which is
    about the app bar's ruler

where_the_caret_lands:
  answer: offset 0 of the line following the cleared group in canonical
    order; the end of the line before it when the group was last; nothing
    when no line is left
  why: the keyboard stays up, so clearing several items is a run of taps

the_last_line:
  answer: zero lines, and the + row. The empty-paragraph guard in _delete
    fires only when the note will not be showing checkboxes afterwards
  why: Keep's own behaviour; the row is what keeps the note reachable

the_same_rule_for_the_ticked_sweep:
  answer: deleteCheckedItems may now empty the note too. hide with
    deleteCheckedItems still inserts the paragraph, because it turns the
    mode off in the same transaction
  why: one rule to state and to test; two commands that empty a checklist
    should not leave it in two different states

where_the_plus_row_is_drawn:
  answer: inside the wrapper, in three cases - after the last unticked
    line; above the checked-section header when every line is ticked; and
    by the screen itself when the document holds no line at all
  why: a row inserted among the page's items shifts the window the editor
    maps onto the root's children and degrades the caret
    (widgets/drawn_rows.dart). With no line there is no wrapper to ride

the_plus_row_on_a_read_only_note:
  answer: absent, as the drag handle is - not present and inert as the
    checkbox is
  why: a control whose only purpose is to add is a control that lies when
    it cannot
```

# Acceptance Criteria

```yaml
- given: a checklist with the caret in a line
  when:  the note is drawn
  then:  that line shows an X at the end of its row, and no other line does

- given: a word selected inside one line
  then:  that line still shows its X

- given: a selection dragged across two lines
  then:  no line shows an X

- given: a parent with two children, one of them ticked
  when:  the parent's X is tapped
  then:  all three lines are gone - the ticked one from the checked
         section - and the note has no line nested under nothing

- given: the same note
  when:  undo is pressed
  then:  all three lines come back, with their levels and their ticks

- given: a line nested under another
  when:  its X is tapped
  then:  only that line goes, and its parent stays

- given: a line cleared with a line after it
  then:  the caret is at offset 0 of that following line

- given: a checklist showing its boxes
  when:  the note is drawn
  then:  a + List item row stands after the last unticked line, above the
         checked-section header

- given: a checklist whose every line is ticked
  then:  the + row stands above the checked-section header

- given: the + row
  when:  it is tapped
  then:  an empty unticked line is appended at the end of the unticked run
         and the caret is in it

- given: a checklist with one line and nothing ticked
  when:  its X is tapped
  then:  the note holds no line, and the + row is what is on screen

- given: that emptied note
  when:  the + row is tapped
  then:  a line comes back and can be typed in

- given: a note whose every line is ticked
  when:  the ticked items are deleted from the menu
  then:  the note holds no line, and the + row is on screen

- given: a note whose every line is ticked
  when:  the boxes are turned off and the ticked items deleted with them
  then:  the note holds one empty line, because it is no longer showing
         boxes

- given: a note in the trash, or one sync has frozen
  when:  a line is tapped
  then:  no X appears on it, and no + row is on screen

- given: a note not showing its checkboxes
  then:  neither the X nor the + row is on screen
```

- Widget tests drive both controls through the real editor: the X follows
  the caret, a parent's clear takes a ticked child with it, undo restores
  the group, and the + row survives a note cleared to nothing.
- `frontend/doc/architecture/editor-screen.md` records what a clear removes
  and why that is the same run a tick carries, and states the narrowed
  invariant — a note keeps a line unless it is showing checkboxes.
- `fvm flutter analyze` clean and `fvm flutter test` green.

# Evidence

- User report against the shipped app, 2026-08-25, with a Keep screenshot
  in dark mode showing an X at the right of the line holding the caret, and
  no X on any other line
- Maintainer, 2026-09-08, on Keep's emptied checklist: nothing is rendered
  but the always-visible `+ Listeneintrag` row, which stands before the
  checked items
- `frontend/lib/notes/domain/checklist_order.dart` — `groupOf`, and its
  statement of what a parent carries
- `frontend/lib/notes/domain/checklist_view.dart` — `_delete`,
  `deleteCheckedItems`, `hide`, and the `orphans` repair
- `frontend/lib/notes/domain/editor_session.dart` — that a zero-node
  document renders and is merely untappable
- `frontend/lib/notes/presentation/note_editor/widgets/drawn_rows.dart` —
  `CheckedSectionHeader` and `InertToTheEditor`, the shape a drawn row takes
- `frontend/lib/notes/presentation/note_editor/note_editor_style.dart` —
  `_NoteLine._rowsAround`, the slots a wrapper draws around a line
- `doc/adr/0007-checklists-are-a-view.md` — a checklist is a view over one
  content model, so a cleared item is lines removed from that document
