# Show and hide checkboxes as a view over the note

# Abstract

The checkbox toggle Keep's users expect

# Context

ADR-0007 settles the model: one note kind, one document, a rendering mode on
top - every line gains a checkbox when the toggle is on, and inline
formatting survives toggling either way.

# Goal

Implement it against AppFlowy's todo_list nodes: converting paragraph nodes
to todo nodes and back, preserving deltas so bold and italic are not lost in
either direction. This is the feature prototype.md already claims as working
and D8 flags as unbuilt.

# Acceptance Criteria

- One note kind and one document, with a rendering mode on top: every line
  gains a checkbox when the toggle is on.
- Inline formatting survives toggling in both directions.
- Paragraph and todo nodes convert both ways without losing deltas.

# Evidence

- ADR-0007
