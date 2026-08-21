# Show and hide checkboxes as a view over the note

# Abstract

The checkbox toggle Keep's users expect

# Context

ADR-0007 settles the model: one note kind, one document, a rendering mode on
top - every line gains a checkbox when the toggle is on, and inline
formatting survives toggling either way.

Preparation took that literally, and it changes the mechanism the task was
first written with. The checkbox is **additive**: a line keeps its own block
type and its own rendering, and gains a box in front of it. An H1 line stays
H1-sized with a box; a bulleted line keeps its bullet and gains a box. So
nothing converts to AppFlowy's `todo_list` node - that node type is not used
at all, and the four bracket shortcuts that produce one (`[] `, `-[] `,
`[x] `, `-[x] `) are removed, because Keep does not turn typed brackets into
a checkbox and neither should this.

What carries the state is the document itself: `checkboxes` on the document
root says the mode is on, and `checked` on a line says that line is ticked.
Both are inside `content_json`, so there is no wire change, no schema change
and nothing the server could read (ADR-0001, ADR-0011).

# Goal

Turn checkboxes on from the editor's add sheet, and manage them from a new
overflow menu in the note's app bar that exists only while they are on:
hide them, clear every tick, or delete the ticked lines. Hiding a list that
has ticks asks first whether to delete them.

# Acceptance Criteria

- The add sheet's Checkboxes entry turns the mode on; every line of the note
  then carries a box. The entry is absent while the mode is on, and disabled
  on a note this device may not write.
- A line keeps its own rendering under the mode: an H1 line stays H1, a
  bulleted line keeps its bullet, and inline bold/italic/underline is
  unchanged. Turning the mode off leaves every line exactly as it was.
- A ticked line renders struck through and dimmed, at its own size.
- The app bar carries an overflow menu while and only while the mode is on:
  `Hide checkboxes` always, and `Uncheck all items` and `Delete checked
  items` only while at least one line is ticked.
- Hiding with at least one line ticked asks `Delete checked items?` with
  `Delete` and `Keep`. Delete removes those lines, Keep leaves their text.
  Dismissing the dialog cancels the hide and changes nothing.
- Ticks do not survive hiding: showing the boxes again gives every line an
  empty box.
- The mode and every tick survive closing and reopening the note, and reach
  another device as part of the note's ordinary snapshot.
- Typing `[] ` on an empty line leaves the characters as text.
- While checkboxes are on, typing `- `, `* ` or `1. ` leaves the characters
  as text rather than converting the line to a list, which is what Keep
  does. With checkboxes off they convert as they do today.
- Undo reverses each of show, hide, uncheck-all and delete-checked as one
  step.
- A read-only note and a note in the trash show their boxes and refuse to
  tick them.

# Evidence

- ADR-0007
- Google Keep behaviour
