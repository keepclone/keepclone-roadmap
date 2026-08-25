# Clear a checklist line and everything under it

# Abstract

A checklist line with the caret in it gets an `×` at the note's right edge
that removes the line and everything nested under it.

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

What is not in place is the trigger. The editor has a *selection*, not a
focused line, and nothing in `NoteLineGutter` or beside it reads one — the
gutter is built per line from the block wrapper and knows only its node.

# Open Questions

```yaml
what_counts_as_focused:
  question: which line shows the control - the one holding a collapsed
    caret, or any line the selection touches
  why_open: the two differ on a selection dragged across three lines, where
    "the focused line" has no single answer and an X that deletes three
    items on one tap is not what the screenshot shows
where_it_sits:
  question: whether the control is inside the note's 16dp column or on the
    edge of the screen
  why_open: B025 puts the app bar's actions on that same ruler, and the
    screenshot's X is close enough to the edge that either reading fits
the_last_line:
  question: what a note holds after its only line is cleared
  why_open: the document needs a line to put the caret in, so clearing the
    last one either leaves an empty line or turns the checkbox mode off.
    Keep leaves an empty item
the_caret:
  question: where the caret lands after a clear
  why_open: deleteCheckedItems has no answer to give because nothing was
    focused; here something was, and the line it was in is gone
```

# Goal

**A checklist item can be taken away as an item, in one tap, with its
children.**

The line the caret is in carries an `×` at the end of its row, and only
that line does. Tapping it removes that line and every line nested under
it — ticked and unticked, wherever the ticked ones have got to — in one
transaction, which the strip's undo puts back whole. No line is left
nested under nothing.

It is a control on the note's content, so it obeys the same rules the rest
of them do: absent on a note this device may not write and on a note in the
trash, and carrying an accessible name rather than only a tooltip.

# Acceptance Criteria

```yaml
- given: a checklist with the caret in a line
  when:  the note is drawn
  then:  that line shows an X at the end of its row, and no other line does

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

- given: a note in the trash, or one sync has frozen
  when:  a line is tapped
  then:  no X appears on it

- given: a note not showing its checkboxes
  when:  a line has the caret
  then:  no X appears
```

- Widget tests drive the control through the real editor: the X follows the
  caret, a parent's clear takes a ticked child with it, and undo restores
  the group.
- `frontend/doc/architecture/editor-screen.md` records what a clear removes
  and why that is the same run a tick carries.
- `fvm flutter analyze` clean and `fvm flutter test` green.

# Evidence

- User report against the shipped app, 2026-08-25, with a Keep screenshot
  in dark mode showing an X at the right of the line holding the caret, and
  no X on any other line
- `frontend/lib/notes/domain/checklist_order.dart` — `groupOf`, and its
  statement of what a parent carries
- `frontend/lib/notes/domain/checklist_view.dart` — `_delete`,
  `deleteCheckedItems`, and the `orphans` repair
- `frontend/lib/notes/presentation/note_editor/widgets/note_line_gutter.dart`
  — what a line draws beside itself today, and that it knows only its node
- `doc/adr/0007-checklists-are-a-view.md` — a checklist is a view over one
  content model, so a cleared item is lines removed from that document
