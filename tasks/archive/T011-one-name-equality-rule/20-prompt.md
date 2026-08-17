# Execution Prompt

Migrated from the legacy roadmap. Read `10-description.md` first: this
prompt assumes its context and evidence and does not repeat them.

---

Add namesMatch(a, b) beside compareNames in
frontend/lib/core/util/name_order.dart, folding case and accents so equality
matches the ordering rule - Strasse and Straße must not sort as one thing
and count as two. Replace the toLowerCase() comparisons in
LabelIndex.findByName and LabelRepository._collapseDuplicateNames with it.
Note the behaviour change: an existing account may hold two labels that now
collapse, so check the merge path handles it and say so in the commit
message. Run `fvm flutter analyze` and `fvm flutter test`.
