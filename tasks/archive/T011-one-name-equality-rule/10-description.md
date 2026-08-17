# One name-equality rule beside compareNames

# Abstract

Names sort by one rule and match by another

# Context

name_order.dart exists because the same rule re-decided at each list is a
rule that drifts, and LabelIndex orders by name folding case and accents.
Equality is toLowerCase() in two separate places - LabelIndex.findByName,
which decides whether typing a name reuses an id, and
LabelRepository._collapseDuplicateNames, which decides whether entries alias
after a merge. So Strasse and Straße sort as one thing and count as two.

# Goal

Add namesMatch(a, b) beside compareNames, fold accents, and use it in both
places.

# Acceptance Criteria

- One rule decides both ordering and equality, folding case and accents.
- LabelIndex.findByName and LabelRepository._collapseDuplicateNames both use
  it.
- The merge path handles an existing account that holds two labels which now
  collapse, and the commit message says so.

# Evidence

- architecture-and-drift-review.md C2
- label_index.dart:131-137
- label_repository.dart:179-196
- name_order.dart
