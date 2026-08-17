# Drag to reorder checklist items

# Abstract

Keep shows a drag handle per checkbox line

# Context

Keep shows a drag handle beside each checkbox line. Reordering rewrites node
order inside the document, so it needs no rank strings and no wire change -
it is one more local edit that syncs as the whole note. It was deferred out
of v1 deliberately: the toggle is the feature, the handle is the polish.

# Goal

With checkboxes shown, each line gets a drag handle and can be moved within
the note.

# Acceptance Criteria

- Each checkbox line has a drag handle and can be moved within the note.
- Reordering produces an ordinary local edit: no rank strings, no wire
  change.

# Evidence

- ADR-0007
