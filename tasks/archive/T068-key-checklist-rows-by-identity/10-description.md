# Key checklist rows by identity, not line

# Abstract

The checklist editor keys each row's field and widget by line index, so
a line added or removed above the focused row (another device's edit,
an undo) hands that row's `EditableText` a different controller. The
keyboard restarts, and under `B070`'s rule the composing region is
cleared. `ChecklistRow` has no identity to key by. The document already
has one: the line's key.

# Context

```yaml
mobile/lib/notes/editor/checklist_fields.dart:
  keep(lines)       a field stays at its index, so a shifted row is drawn
                    by its neighbour's field
note_checklist_body.dart:
  _rowKeys          a GlobalKey per line; DraggingRow ValueKey per line
B070 (review):      carriedRowRegion carries a row's region through the
                    whole body and clears it when a line moves above
core ChecklistRow:  {line, parent, context}, three scalars (F122)
core Line.key:      a mark value on the line's \n (ADR-0039 r20, D19);
                    minted from the \n's id while boxes show
```

What `Line.key` does (`core/doc/architecture/document.md`):

```yaml
survives:   an edit above, a tick, a drag (a placement write), a return
            inside the item (the head keeps it), a join (the survivor
            takes the first line's attributes), the undo of a deletion
            (the mark comes back with the text)
missing:    on a line another device typed while its boxes were hidden,
            merged into a note that shows them; a copied key (two
            returns in one item on two devices) reads as none on the
            second line
not usable: the \n's own Loro id: an undo re-creates it and a join
            keeps the lower line's \n
```

So a row's identity is the key the order reads for its line, else the
key its `\n` would mint, which is also what a later mint writes. **A
message change, so it runs alone**: after `F142` and before `F117`. The
old client had no such restart (AppFlowy edits nodes, not indices), and
v2 holds what it had.

# Goal

A row keeps its field, focus and open composition when lines are added
or removed above it, on this device or another. A drag in progress
never draws one row's picture for another.

# Acceptance Criteria

- `ChecklistRow` carries `id`: stable across edits that leave the line
  in place, the same on every device holding the same document, and
  unique within each section. The facade doc says what it survives.
- Bindings regenerated, the collision check prints nothing.
- Core tests, each seen red first: the id survives a line inserted and
  one deleted above, a return inside the row, a join onto it, a drag
  and an undone deletion. Two synced devices answer the same ids,
  keyless rows included. No section answers one id twice.
- `ChecklistFields`, the row widgets and the drag's row keys use `id`.
- Widget tests, each seen red first: a focused, composing row keeps
  its controller, focus and composing region when a line is added
  above it, and again when one is removed. A drag stays correct when
  a line is added above mid-drag.
- `mobile/doc/architecture/editor.md` and the core's
  `application-api.md` say how rows are keyed, each with a trap.
- The core and mobile gates are clean.

# Evidence

- `B070`'s plan V3, and its editor.md section "A row's composition is
  carried through the body, on its line", which documents the restart.
- `core/doc/architecture/document.md`, "The checklist's order: keys and
  placements" and "Loro's undo re-inserts deleted text under new ids".
