# Map Keep list items to checklist nodes

# Abstract

listContent carries text and checked state per item

# Context

A Keep checklist arrives as listContent, an ordered array of items each with
text and isChecked, optionally indented under a parent.

# Goal

Map it to the todo nodes F008 introduced, preserving order, checked state
and one nesting level. Without F010's indentation a nested list flattens,
which is data loss of the quiet kind - the text survives, the structure does
not.

# Acceptance Criteria

- listContent maps to todo nodes, preserving order, checked state and one
  level of nesting.
- A nested list does not flatten: the structure survives, not only the text.

# Evidence

- ADR-0007
- Google Takeout listContent schema
- F008
