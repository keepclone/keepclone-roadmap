# Key checklist rows by identity, not line

# Abstract

The checklist editor keys each row's field and widget by line index, so
a line added or removed above the focused row - a remote edit, a deleted
item - hands that row's `EditableText` another row's text, restarting
the keyboard and clearing its composing region. `ChecklistRow` names no
identity to key by.

# Context

```yaml
mobile/lib/notes/editor/note_checklist_body.dart:
  :46-54  _rowKeys, a GlobalKey per line;  :96, :108  the row keys
mobile/lib/notes/editor/checklist_fields.dart:
  :110-118  keep(lines): a field stays at its index, so a shifted row is
            drawn by its neighbour's field; :123-134 shiftAfter covers
            only a return typed here
core/crates/keepclone-core/src/application/messages.rs:1271-1281:
  ChecklistRow { line, parent: Option<u32>, context }
core/crates/keepclone-document/src/model.rs:229-245:
  Line.key, minted per line while boxes show (loro/body.rs:112)
```

`B070` (review) accepts a restart when a row moves line; its plan's V3
names this case and fix (row identity from the core, touching the
drag's keys) as out of scope. **A message change, so it runs alone**,
after `B070` and `F139`, before `F117`: the old client had no such
restart (AppFlowy edits nodes, not indices), and v2 holds what it had.

Open: whether `Line.key` survives a return mid-item, a join and a drag,
or a new identity is needed.

# Goal

A row keeps its field, focus and open composition when lines are added
or removed above it, on this device or another.

# Acceptance Criteria

- `ChecklistRow` carries a documented stable identity; bindings
  regenerated; `ChecklistFields`, row and drag keys use it.
- Widget test, red first: a focused composing row keeps its controller
  and range when a line is inserted and one removed above it.
- A core test: the identity survives an edit above the row.
- `mobile/doc/architecture/editor.md` states the keying with a trap.
- The core and mobile gates are clean.

# Evidence

- `B070`'s `30-plan.md` V3; the lines above, at `72033c8`
