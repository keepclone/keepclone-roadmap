# Record the checklist implementation in ADR-0007

# Abstract

The ADR states the model, not the mechanics

# Context

ADR-0007 settles that checklists are a view and says why the two-note-kinds
design is wrong, but says nothing about how the view is achieved.

# Goal

Revise it with what F008 to F010 actually did: which AppFlowy node types
carry a checklist, how deltas survive the toggle, where checked state lives
in the document, and what the toggle does to a note that mixes both. Same
pass updates prototype.md's checklist claim.

# Acceptance Criteria

- ADR-0007 records which AppFlowy node types carry a checklist, how deltas
  survive the toggle, where checked state lives in the document, and what
  the toggle does to a mixed note.
- prototype.md's checklist claim matches what shipped.
- Every ADR whose reasoning the revision affects is named and updated in the
  same pass.

# Evidence

- ADR-0007
- CLAUDE.md ADR rules
