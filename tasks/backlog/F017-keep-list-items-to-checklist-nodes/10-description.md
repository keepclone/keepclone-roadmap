# Map Keep list items to checklist nodes

# Abstract

listContent carries text and checked state per item

# Context

A Keep checklist arrives as listContent, an ordered array of items each with
text and isChecked, optionally indented under a parent.

# Goal

Map it to the model `F008` built, preserving order, checked state and one
nesting level. Without `F010`'s indentation a nested list flattens, which is
data loss of the quiet kind - the text survives, the structure does not.

**`F008` introduced no node type**, which this task said until 2026-08-21
and which was never true of what shipped. A checklist is ordinary lines: the
document root carries `checkboxes`, each line carries `checked`, and every
line keeps whatever block type it already had. So an imported item is a
paragraph with `checked` on it, not a `todo_list` node - and an imported
list turns the flag on for the note.

# Acceptance Criteria

- `listContent` maps to lines carrying `checked`, under a note whose
  document root has `checkboxes` set, preserving order, checked state and
  one level of nesting.
- A nested list does not flatten: the structure survives, not only the text.

# Evidence

- ADR-0007
- Google Takeout listContent schema
- F008, and its `30-plan.md` for the model that shipped
- F010, for what one level of nesting means here

# Open questions

- **Does the Takeout archive carry the nesting at all?** `F010` rests part
  of its case on it and nobody has opened one. If it does not, this task's
  second criterion is unreachable rather than unmet, and should go.
