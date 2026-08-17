# Execution Log

## 2026-08-13 — agent — context read, one plan correction

Read `00-meta.yml`, `10-description.md`, `20-prompt.md`, `30-plan.md`, both
`CLAUDE.md` files, `doc/adr/README.md` (nothing there decides name
equality; ADR-0018 decides the label states and the union merge this
change rides on), the label section of `frontend/doc/architecture.md`, and
the code: `core/util/name_order.dart`, `notes/domain/label_index.dart`,
`notes/domain/label_service.dart`, `notes/domain/label_entry.dart`,
`notes/data/label_repository.dart`, plus the three test files that cover
them. `depends_on` is empty, so nothing gated this.

**The plan named the wrong class.** `_collapseDuplicateNames` is
`LabelService`'s, not `LabelRepository`'s — T005 moved the labels domain's
writes out of the repository, and the repository is rows only now. The
evidence's `label_repository.dart:179-196` is a pre-T005 line reference;
the code is `label_service.dart:197-214`. Same method, same two
`toLowerCase()` call sites the task is about, so the scope is unchanged.
Plan updated.

Three findings that shaped the design:

- **`namesMatch` is not `compareNames(a, b) == 0`.** `compareNames` breaks
  a fold tie with the originals so the order is *total* — "Strasse" and
  "Straße" always land the same way round — so it returns non-zero for
  exactly the pair this task is about. The shared rule is the fold, which
  is the comparator's primary key; equality asks that and stops.
- **A third `toLowerCase()` exists**, in `labels_screen.dart:211`, but it
  is a substring filter rather than an equality test. Out of scope, and
  recorded as a follow-up rather than swept in.
- **`LabelIndex.active` is already in name order**, which is a documented
  guarantee of that class. Names that match therefore sort adjacent, so
  the duplicate grouping is one pass over the display order rather than a
  map keyed by a folded name — that key would have to be public, and a
  public fold invites callers to compare folds by hand and skip
  `namesMatch`.

**Next:** add `namesMatch`, then the two call sites.

## 2026-08-13 — agent — the rule, both call sites, and the docs

`namesMatch(a, b)` sits beside `compareNames` in `name_order.dart` and
reuses the same private `_fold`. It does not trim: `compareNames` does not
either, and a trimming equality would re-open the same split it closes —
" work" would count as "work" while sorting somewhere else entirely.
Trimming stays where it already was, on the typed input in
`LabelIndex.findByName`.

`findByName` now asks `namesMatch`, skipping entries with no display name
so that a merged or purged entry still cannot answer to the empty string —
the old `displayName?.toLowerCase() == wanted` gave that for free through
the null, and folding `?? ''` would have quietly lost it.

`LabelService._collapseDuplicateNames` groups through
`_groupsSharingAName`, a single pass over `LabelIndex.active` that starts a
new group when the next label does not match the current one. The
winner-picking comparator came out as `_oldestFirst`, unchanged in rule.
Each group is sorted as a copy, so finding the groups and picking the
winner stay independent of each other.

`frontend/doc/architecture.md` gained the equality half of the paragraph
that already described the sort, and the merge-path consequence.

**Next:** tests, then `fvm flutter analyze` and `fvm flutter test`.

## 2026-08-13 — agent — twelve tests, and a clean run

Added: five on `namesMatch` (the two spellings are one name and still sort
adjacent; case and accents fold; different names do not match; comparing
equal is *not* the test for the same name; whitespace is not trimmed),
four on `findByName` (case, accent, a trashed name still found so
restoring beats duplicating, and an entry with no name answering to
nothing — not even to `""`, which the old null comparison gave for free),
and three on `LabelService` (a spelling differing only by accent is the
same label; renaming onto another spelling is refused; two spellings an
older build allowed collapse on the next record).

The last one is the acceptance criterion about the merge path. It seeds
both rows through `LabelRepository.writeAll` — an account that already has
them, which `create` would now refuse — and then applies a record carrying
an *unrelated* label, which is what proves the collapse reads the whole
set. The older entry wins and the loser resolves to it, so a note carrying
the loser is unaffected.

This worktree had no generated code: `fvm flutter analyze` first reported
881 errors, all of them missing `lib/_gen` output and an unresolved
`analysis_options.yaml` include. `fvm flutter pub get` and `fvm dart run
build_runner build --delete-conflicting-outputs` fixed it — nothing to do
with this change.

`fvm flutter analyze`: **No issues found.**
`fvm flutter test`: **604 passed, 9 skipped** (the integration tests, no
backend at localhost:8080), against 592 before — the same 592, plus the
twelve added here.

One thing deliberately left: `labels_screen.dart:211` filters the label
list with `toLowerCase().contains()`. That is a substring search, not an
equality test, so it is not one of this task's two call sites — but it
means typing "strasse" does not find "Straße" in the maintenance list.
Recorded as a follow-up in `50-result.md`.

**Next:** `50-result.md`, then `status: review`.
