# Record the checklist implementation in ADR-0007

# Abstract

The ADR states the model, not the mechanics

# Context

ADR-0007 settles that checklists are a view and says why the two-note-kinds
design is wrong, but says nothing about how the view is achieved.

# Goal

Revise it with what F008 to F010 actually did. The mechanics turned out to
be the opposite of what this task was drafted expecting: **no node type
carries a checklist**. The document root carries `checkboxes`, each line
carries `checked`, every line keeps its own block type and rendering, and
AppFlowy's `todo_list` is not used at all. So there is no conversion, which
is why deltas survive - and no such thing as a note that mixes the two,
which is what this task used to ask the ADR to explain.

What the ADR should carry instead: where the mode and the checked state
live, why a line keeps its own type, what nesting is and where it is lost
(F010), and what the toggle does not touch.

Same pass finishes `doc/prototype.md`'s checklist claim, which `F008`
reworded in place and `F010` completes.

# Acceptance Criteria

- ADR-0007 records where the mode lives, where a line's checked state
  lives, why no node type is introduced and how that is what keeps deltas
  intact, and what hiding the checkboxes costs.
- `doc/prototype.md`'s checklist claim matches what shipped.
- Every ADR whose reasoning the revision affects is named and updated in the
  same pass. ADR-0006 is the likely one, since narrowing what AppFlowy is
  used for is `F062`'s subject and lands in the same milestone.

# Evidence

- ADR-0007
- CLAUDE.md ADR rules
