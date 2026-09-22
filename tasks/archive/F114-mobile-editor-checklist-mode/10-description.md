# Build the editor's checklist mode in mobile/

# Abstract

With checkboxes shown, Keep's editor is one field per line, and none of
that exists in `mobile/`: no checkbox, no indent, no drag reorder, no
checked section and no checklist menu.

# Context

Unit 8 of `F100`, and the second half of the editor. It follows `F113`,
whose input layer it reuses unchanged, and `B041`, whose `view` every
operation now names. It works against `F110`'s interface and `F108`'s
session surface, and starts from the `main` that carries `F112`.

`ADR-0039` holds a note's body as one text with attributes per line.
Showing checkboxes is a register on the note; **a tick sets `checked`
and moves nothing**, the checked section is a *view*, and a checklist
line's place is a rank on the line, so a drag rewrites placements and
never text (r13, r14, r17, r18, r20, r21). r12 makes each line a field
of its own while boxes show — which is also what Keep does, and why
Keep's selection stops at a checklist line. `ADR-0007` is the record
this shape came out of; `ADR-0039` supersedes it and its `binds` are
`frontend/` paths only.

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
per-line:      a field per row, its own focus, and the caret moving
               between rows
the checkbox:  tick and untick as core operations
indent:        one level, sideways on the row's handle
reorder:       drag a row by its handle, the only way to move one
               (ADR-0039 r13: a tick that moves nothing leaves only a
               drag to move)
the checked section: the ticked rows, its count label, its fold, and the
               greyed context row for an unticked parent
the menu:      show/hide checkboxes, uncheck all, delete checked items
the reference: frontend/lib/notes/presentation/note_editor/widgets/
               {note_line_row, note_line_gutter, note_line_clear,
                note_checkbox, note_drag_handle, checklist_menu,
                delete_checked_items_dialog, reordering_line, drawn_rows}
               and checked_section.dart, line_reorder_controller.dart,
               line_reorder_drag.dart, checked_items_label.dart —
               Keep's behaviour, not code to port
```

Selection stopping at a checklist row is a consequence of the per-line
fields, not something to implement — and it is what Keep does, so it is
not a defect to work around.

## What preparation settled

The three questions this page carried are answered, and two of the
answers are the core's rather than a choice:

- **Hiding checkboxes** puts the text into the checklist's order and
  clears every tick, key and placement in one commit
  (`hide_checkboxes(delete_checked)`; `document.md`, "Checkboxes"). What
  is left to the shell is whether to ask about the ticked items, and it
  asks, as Keep and `frontend/` do.
- **A drag** is one `Drag { line, gap }` on drop. `ADR-0039` D11 gives a
  drag one placement write; a move per frame would be an undo step per
  frame.
- **The menu** is `frontend/`'s wording verbatim, which was taken from
  Keep.

**This unit is blocked on one small core change.** Every checklist
*operation* already exists on the application API and in the committed
bindings — `ShowCheckboxes`, `HideCheckboxes`, `SetChecked`,
`UncheckAll`, `DeleteCheckedItems`, `AppendItem`, `Indent`, `Outdent`,
`Drag`, `DeleteLine`. What is missing is the *answer*: `Note.lines` is
the body in **text order**, and `Line` carries `checked` and `indented`
and no key, parent or rank. The checklist's resolved view —
`Checklist::of` in `keepclone-document`, which `preview.rs` already
reads for the card — never reaches the editor's `Note`. After one drag
the text order is not the checklist's order, so no shell can draw the
rows, and deriving them in Dart would put a checklist rule in the shell.
`30-plan.md` names the change; it is a task of its own, run alone before
this one, as `B041` was.

# Goal

A person turns a note into a checklist on a phone: ticks items, indents
one level, drags them into order, sees the ticked ones in the checked
section, and clears them — with every one of those a core operation.

# Acceptance Criteria

- Checkboxes shown gives a field per row; hidden gives `F113`'s single
  field over the body, and both use `input/` unchanged, the row passing
  its line's start as `baseScalars`.
- Return, backspace at offset 0, indent and outdent behave as Keep does,
  driven from key events where the platform reports no value.
- Moving focus between rows sends `CaretMoved`, and a test pins that two
  items edited in turn undo one at a time.
- Tick, untick, indent, outdent, reorder, uncheck all, delete checked
  items, add an item and clear a line are all core operations; no Dart
  code decides what a checklist is, what a tick carries with it, or what
  order the rows read in.
- The rows are drawn from the checklist view the core answers — the
  unchecked rows, then the checked ones, each naming its line, its
  rendered parent and whether it is a context row. Nothing under
  `mobile/lib/notes/editor/` sorts, ranks or compares.
- A drag lands as one `Drag { line, gap }` on drop, and the order it
  produces is still there after leaving the note and opening it again.
- A checklist operation refused as `ViewOutOfDate` reconciles once, is
  not retried, and cannot loop.
- Widget tests cover the mode against the hand-written fake, with no
  core library present.
- `cd mobile && fvm flutter analyze` clean, `cd mobile && fvm flutter
  test` green, `cd mobile && fvm dart format --output=none
  --set-exit-if-changed .` clean, and `cairn arch check` naming nothing
  under `mobile/`.
- `mobile/doc/architecture/editor.md` covers checklist mode and carries
  what this unit learns as `trap:` blocks; nothing under `frontend/`,
  `core/`, `mobile/lib/core/`, `mobile/test/support/` or
  `mobile/packages/` is edited.

# Evidence

- `ADR-0039` r2, r11, r12, r13, r14, r16, r17, r18, r20, r21; `ADR-0015`;
  `ADR-0038` r4 as revised; `ADR-0007` as superseded
- `core/doc/architecture/document.md`, "Checkboxes" and "The drag"
- `core/doc/architecture/application-api.md`, "The editor session" and
  "An offset is counted in the view the operation names"
- `U009`'s `50-result.md` — "What r12 looks like now it has run"
- `F113`'s `30-plan.md` and `50-result.md`; `B041`'s `50-result.md`
- `frontend/doc/architecture/editor-screen.md` and the widgets listed
  above, as the reference for Keep's behaviour
