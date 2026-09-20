# Build the editor's checklist mode in mobile/

# Abstract

With checkboxes shown, Keep's editor is one field per line, and none of
that exists in `mobile/`: no checkbox, no indent, no drag reorder, no
checked section and no checklist menu.

# Context

Unit 8 of `F100`, and the second half of the editor. It follows `F113`,
whose input layer it reuses unchanged, and works against `F110`'s
interface and `F108`'s session surface.

`ADR-0007` settles that a checklist is a **view over an ordinary note**
rather than a second kind of note, and `ADR-0039` r12 that with
checkboxes shown each line is a field of its own — which is also what
Keep does, and why Keep's selection stops at a checklist line.

`U009` measured the per-line half and it is the same layer:

```yaml
one input layer under both modes:
  a per-line field sends the same operations with the line's start added
  a return and a backspace at offset 0 are read from key events, because
  a field with nothing to delete reports no value at all
  focus landing on another line sends caret_moved, which ends the typing
  undo step — without it a checklist undoes two items at once
```

## What this unit draws

```yaml
per-line:      a field per line, its own focus, and the caret moving
               between lines
the checkbox:  tick and untick as core operations (ADR-0007)
indent:        one level, as ADR-0039 r2 allows and Keep does
reorder:       drag a line, which is the only way to move one
               (ADR-0039 r13: a tick that moves nothing leaves only a
               drag to move)
the checked section: where ticked items go, and the label above them
the menu:      show/hide checkboxes, uncheck all, delete checked items
the reference: frontend/lib/notes/presentation/note_editor/widgets/
               {note_line_row, note_line_gutter, note_line_clear,
                note_checkbox, note_drag_handle, checklist_menu,
                delete_checked_items_dialog, reordering_line, drawn_rows}
               and checked_section.dart, line_reorder_controller.dart,
               line_reorder_drag.dart, marker_typing.dart,
               checked_items_label.dart
```

Selection stopping at a checklist line is a consequence of the per-line
fields, not something to implement — and it is what Keep does, so it is
not a defect to work around.

## Open questions

- Whether hiding checkboxes again on a note with ticked items keeps the
  checked section's order, and what Keep does; the core owns the answer
  and this unit has to ask for it.
- Whether a drag reorder sends one rank move at the end or a move per
  frame. One command at the end is the cheaper default; nothing has
  measured either.
- What the checklist menu's wording is; `F059` and Keep are the
  references.

# Goal

A person turns a note into a checklist on a phone: ticks items, indents
one level, drags them into order, sends the ticked ones to the checked
section, and clears them — with every one of those a core operation.

# Acceptance Criteria

- Checkboxes shown gives a field per line; hidden gives `F113`'s single
  field over the body, and both use one input layer.
- Return, backspace at offset 0, indent and outdent behave as Keep does,
  driven from key events where the platform reports no value.
- Moving focus between lines sends `caret_moved`, and a test pins that
  two items edited in turn undo one at a time.
- Tick, untick, indent, outdent, reorder, uncheck all and delete checked
  items are all core operations; no Dart code decides what a checklist
  is.
- A drag reorder lands as a rank move (`ADR-0015`) and survives a sync
  pass.
- Widget tests cover the mode against the hand-written fake, with no core
  library present.
- `cd mobile && fvm flutter analyze` clean, `fvm flutter test` green,
  `cairn arch check` clean.
- `mobile/doc/`'s editor page covers checklist mode; nothing under
  `frontend/` is edited.

# Evidence

- `ADR-0007`, `ADR-0039` r2, r11, r12, r13, r16
- `U009`'s `50-result.md` — "What r12 looks like now it has run"
- `frontend/doc/architecture/editor-screen.md` and the widgets listed
  above, as the reference for Keep's behaviour
