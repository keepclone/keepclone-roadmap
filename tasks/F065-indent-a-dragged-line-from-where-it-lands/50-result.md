# Result

# Commit

```text
feat(editor): indent a dragged checklist line from where it lands

A drop could not aim inside a family and never changed a level, so a
nested line dragged to the end of a note stayed nested and silently
adopted whatever unindented line now stood above it. Keep flattens a
child dragged past the end of its scope and nests a line dropped into
one; this is that rule, in both directions.

The slots widen to match: a line with nothing under it aims at every
gap in the unticked run, and only a line heading a family still aims
between families - landing inside one would leave its children at two
levels. The level itself is written in the transaction the move already
is, so it is one undo, and a drop back into the slot the line came from
still writes nothing at all.

Nothing crosses the wire that did not before: indent is an attribute
inside content_json.

Closes F065
```

# Summary

`ChecklistOrder.unitsFor` now answers a different slot list depending on what
is being dragged, and `ChecklistView.moveLine` writes one more attribute.
Nothing in the presentation layer learned about levels: it asks for a list of
units and a slot index, and both keep their meaning, so `line_reorder_*` took
no code change.

The rule is `ChecklistOrder.indentAfterDrop(reading, unit)` — the head takes
the level of the line immediately below the whole run once it stands in that
reading, and 0 where there is none. One departure from the plan, argued in
`40-log.md`: a unit carrying children answers 0 outright rather than relying
on the slot list to keep an unindented line below it. A note whose first
unticked line is nested — reachable by ticking a parent and unticking its
child — otherwise made a family drag nest a head under nothing.

A reviewer should start at `indentAfterDrop` and the `the level a drop lands
at` group in `checklist_view_test.dart`, which is the six reported cases
letter for letter.

# Changes

```yaml
frontend/lib/notes/domain/checklist_order.dart:
  unitsFor:         a line heading no family in the unticked run makes every
                    line a unit of one, so the gaps inside a family are drop
                    targets; a line heading one still groups the families,
                    and carries its children. The closed-unit rule the old
                    doc comment explained is gone with it.
  indentAfterDrop:  new. The rule, as arithmetic over a list of lines: the
                    level of the line below the run, 0 at the end of it, and
                    0 for any run carrying children.
  _headsAFamily:    new, private. Read in the unticked run, so a parent whose
                    only child is ticked heads none.

frontend/lib/notes/domain/checklist_view.dart:
  moveLine:         writes the level on the dragged head, between the re-rank
                    and the orphan repair, in the one transaction the move
                    is. Its doc comment says what a drop now writes and why
                    the repair still has the last word.
  _indent:          new, private. The counterpart to _outdent.

frontend/lib/notes/presentation/note_editor/line_reorder_drag.dart:
  class doc only:   "a unit is a family, not a line" is no longer true for
                    most drags. No code touched.

frontend/doc/architecture/editor-screen.md:
  'A checklist line is dragged by its handle':
                    what a unit is now and what decides it, the level a drop
                    writes, the no-op drop, and that the lifted row previews
                    nothing of the level it will land at.

frontend/test/notes/checklist_order_test.dart:
  'the units a drag moves among':   both branches, and a parent whose only
                                    child is ticked
  'the level a drop lands at':      new. The rule over a list of lines.

frontend/test/notes/checklist_view_test.dart:
  readingOf/aNoteReading:           new helpers. A note read and written in
                                    the two-space notation the task's
                                    examples use.
  'a nested line moves between two under the same parent':
                                    kept as a claim, reshaped so the move
                                    stays inside the family - its old note
                                    dragged a line past its last sibling and
                                    required it to stay nested, which is the
                                    behaviour this task reverses.
  'the level a drop lands at':      new. The six reported cases, a family
                                    landing flat, the family that must not
                                    read a level off a nested line below it,
                                    and the drop that writes nothing.

frontend/test/notes/note_line_reorder_test.dart:
  'a line dropped into one comes out nested':
                                    new. One drag on the real widget, from
                                    the handle, that nests the line it
                                    dropped into a family.
```

# Tests

```text
fvm dart format .      Formatted 308 files (0 changed)
fvm flutter analyze    No issues found!
fvm flutter test       All tests passed!  (1820, up from 1803)
cairn arch check       no findings
```

Baseline for all four was taken on `main` before the first edit and was
identical but for the count (`40-log.md`).

Not run, and not part of the gate: `frontend/tool/golden_path_check.py` and
`test_live/` need a device and a running stack, and neither covers the
editor's drag.

**By hand, on a device, still owed.** The plan asks for the first and last of
the six examples dragged with a finger, once the gate is green — the drag
feel is the one thing a widget test cannot report. The end-to-end widget test
covers the mechanism (handle, geometry, drop, level), not the feel.

# Documentation

- `frontend/doc/architecture/editor-screen.md` — the drag section, as above.
- `line_reorder_drag.dart` — its class doc only.
- **Left alone deliberately:** ADR-0007 still holds without a word changed. A
  flat `indent`, positional parentage and one level are what this task
  changes the *writing* of, not the meaning. No trap was added: nothing here
  took real effort to work out that the code and its doc comments do not now
  say outright.

# Follow-up

- **An unticked child of a ticked parent draws nested under nothing.** The
  note that made the family guard necessary — tick a parent, untick its child
  — leaves a nested line at the top of the unticked run with no visible
  parent. `drawnParentFor` solves the mirror case (a ticked child of an
  unticked parent) and there is no counterpart for this one. Out of scope
  here; it predates this task and is a rendering question, not a drag one.
- **A family drag still cannot reach every gap.** Landing inside another
  family is refused because the model has one level. If a second level ever
  arrives, `indentAfterDrop`'s children guard is the first thing that changes.
