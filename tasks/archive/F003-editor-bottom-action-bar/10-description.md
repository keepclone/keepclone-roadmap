# Editor bottom action bar

# Abstract

The editor has five app-bar actions and nothing else

# Context

The editor has five app-bar actions - undo, redo, labels, pin and archive -
and nothing else. The product spec describes a bottom action bar as the
editor's first delivery, including dialogs that read 'not yet implemented'
for the features behind it.

# Goal

Add the bottom bar from the product spec, left to right: a plus button
opening a sheet (take photo, add image, drawing, recording, checkboxes -
each a not-yet-implemented dialog until its own item lands), a
colour-palette button (sheet, placeholder until F014), undo and redo shown
when history exists, and a more button opening a sheet titled with the last
edit time offering search in note, delete, copy, send and labels. The
placeholders are deliberate: they make the shape visible before the features
exist.

# Acceptance Criteria

- The bar shows, left to right: plus, colour palette, undo and redo when
  history exists, and more.
- The plus and more sheets offer exactly the entries in the goal; each
  unbuilt one opens a plain not-yet-implemented dialog.
- The more sheet is titled with the note's last edit time.
- Labels opens the existing label screen; delete stays inert until the trash
  is wired.
- The bar is built from small private widget classes, not helper methods
  returning widgets.

# Evidence

- note_editor_screen.dart
