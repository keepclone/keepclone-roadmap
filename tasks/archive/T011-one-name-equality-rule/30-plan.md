# Analysis

Position 25 of 34 in the v1 execution order.

One rule for name equality, needed before F005's picker decides whether a
typed name reuses an existing label.

`name_order.dart` folds case and accents to order names; equality is
`toLowerCase()` at two call sites, so "Strasse" and "Straße" sort as one
thing and count as two.

**Correction against the code.** `_collapseDuplicateNames` belongs to
`LabelService`, not `LabelRepository` — T005 moved the labels domain's
writes out of the repository, which is rows only now. The description's
`label_repository.dart:179-196` is a pre-T005 reference; the method is
`label_service.dart:197-214`. Same two call sites, unchanged scope.

Two consequences the design rests on:

- **Equality is not `compareNames(a, b) == 0`.** The comparator breaks a
  fold tie with the originals so the order is total, and so returns
  non-zero for exactly the pair this task joins. The shared rule is the
  fold — the comparator's primary key.
- **`LabelIndex.active` is already in name order**, a documented guarantee
  of that class, so labels that match are adjacent. The duplicate grouping
  is one pass over that order rather than a map keyed by a folded name,
  which would have to make the fold public and invite callers to compare
  folds by hand.

# Implementation Strategy

Add `namesMatch(a, b)` beside `compareNames`, sharing the private `_fold`,
and replace both `toLowerCase()` comparisons with it. No trimming inside
the rule: the comparator does not trim either, and trimming there would
re-open the same split it closes. Typed input keeps its `trim()` at the
call site.

# Files to Modify

- `frontend/lib/core/util/name_order.dart` — `namesMatch`
- `frontend/lib/notes/domain/label_index.dart` — `findByName`
- `frontend/lib/notes/domain/label_service.dart` —
  `_collapseDuplicateNames`
- `frontend/doc/architecture.md` — the label section already describes the
  sort rule; equality belongs in the same paragraph
- the three test files covering these

# Task Checklist

- [x] Add `namesMatch(a, b)` beside `compareNames` in
      `frontend/lib/core/util/name_order.dart`, folding case and accents so
      equality matches the ordering rule — "Strasse" and "Straße" must not
      sort as one thing and count as two.
- [x] Replace the `toLowerCase()` comparisons in `LabelIndex.findByName`
      and `LabelService._collapseDuplicateNames` with it.
- [x] Note the behaviour change: an existing account may hold two labels
      that now collapse, so check the merge path handles it and say so in
      the commit message.
- [x] Update `frontend/doc/architecture.md`.
- [x] Run `fvm flutter analyze` and `fvm flutter test`.

# Risks

- **An account already holding both spellings.** They collapse into an
  alias on the next labels record applied, because the pass reads the whole
  label set rather than the entries the record brought. A device that never
  syncs keeps both until it does; nothing is lost either way, since the
  loser becomes an alias and the notes carrying it still resolve.
- **A name a user meant as distinct.** "Strasse" and "Straße" become one
  label, and the older entry wins the name. Accepted: it is the same rule
  the list is already sorted by, so the pair looked like a duplicate on
  screen before this change too.
