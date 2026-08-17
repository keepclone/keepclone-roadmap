# Sort note titles with accent folding

# Abstract

Ärzte files after Zoo

# Context

NoteSortOrder.title orders in SQL with OrderingTerm.asc(t.title), comparing
UTF-16 code units, so every accented title lands after z - the bug
name_order.dart already fixed for labels, still present here because a Dart
comparator cannot reach into a drift orderBy.

# Goal

Either write a folded column alongside the title or sort that one view in
Dart; the folded column keeps the ordering rule in one place, which is the
point of name_order.dart.

# Acceptance Criteria

- Accented titles sort where a reader expects them, not after z.
- The ordering rule stays in one place, as name_order.dart intends.
- A test covers accented titles in the notes list ordering.

# Evidence

- frontend/doc/architecture.md:344-348
- frontend/lib/notes/data/note_repository.dart:45 - the SQL ordering term
- frontend/lib/core/util/name_order.dart - the rule this view bypasses
