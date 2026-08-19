# Plan

## Analysis

**Where the order is decided.** `NoteRepository.watchNotes`
(`frontend/lib/notes/data/note_repository.dart:32-48`) builds one drift
`orderBy`: `pinned DESC` always, then one term chosen by `NoteSortOrder`. The
title arm is `OrderingTerm.asc(t.title)` — raw column, `BINARY` collation, both
bugs. `watchTrash` has no title order and is not touched.

**Where the rule lives.** `frontend/lib/core/util/name_order.dart` holds
`compareNames`, `namesMatch`, `nameContains` and the private `_fold`:

```dart
String _fold(String value) =>
    removeDiacritics(value.toLowerCase().replaceAll('ß', 'ss'));
```

`LabelIndex._byName` sorts through `compareNames`; nothing else does. A Dart
comparator cannot be handed to a drift `orderBy`, which is the whole reason
this list diverged.

**What writes a note's title.** Production reaches the `notes` table only
through `NoteRepository`, at three sites:

| method | line | writes title |
|---|---|---|
| `insert` | :217 | a note created on this device |
| `update` | :240 | `NoteService.updateTitle` — a retitle in the editor |
| `replace` | :356 | a snapshot from sync, and a conflict copy |

Tests write it directly at 14 further sites (`NotesCompanion.insert` in
`test/core/transactor_test.dart`, `test/database/app_database_test.dart`,
`test/notes/label_service_test.dart`, `test/notes/note_document_test.dart`,
`test/notes/note_service_test.dart`, `test/sync/snapshot_queue_test.dart`,
`test/sync/sync_engine_test.dart`).

**The precedent for a derived column.** `documents.preview` is local, derived
and never sent; `persistence.md:28-42` states the property that makes it safe —
one write path, so nothing can change the content and leave the preview stale.
`title_folded` is the same species with a weaker guarantee (three write paths),
which is what the guard below is for.

**Schema.** `schemaVersion` is 1 with no `MigrationStrategy`, and
`app_database.dart:57-63` says to fold changes in until there is an install
worth migrating. The user confirmed on 2026-08-19 that there is none, so the
column is added to version 1 and no migration is written.

**Memory is not the reason.** The list is already fully materialised —
`watchNotes` has no `LIMIT`, `_groupRows` builds a map of every note, and
`MasonryLayout` packs every card height up front to get an exact scroll extent.
The column is chosen because it costs nothing here and leaves the query
paginable, not because a Dart sort would not fit.

## Implementation Strategy

**Expose the fold, store it, order by it.**

1. `_fold` becomes public `foldName` in `name_order.dart`. All three existing
   callers keep using it, so the rule stays one function. Its doc says what it
   is for — a stored sort key — and what it is not: equality is `namesMatch`,
   in-memory ordering is `compareNames`.
2. `Notes` gains `TextColumn get titleFolded => text()();` — **no default**, so
   `NotesCompanion.insert` requires it and no insert can silently omit it.
3. The three repository write paths write `foldName(title)` beside the title.
4. The title arm of the `orderBy` becomes four terms.

**The order, in full:**

```sql
ORDER BY pinned          DESC,   -- pinning overrides the ordering
         title_folded = ''  ASC,   -- titled first; 0 before 1
         title_folded     ASC,   -- the alphabet, folded
         updated_at      DESC,   -- the untitled tail, newest first
         id              ASC     -- total, so nothing swaps between emissions
```

`id ASC` is one term and it is what makes the ordering assertable: `updatedAt`
is stored to the second, so two untitled notes written in the same one would
otherwise tie and SQLite would be free to return them either way round.

**Shape of the switch.** Each order becomes a *list* of terms rather than one
term, since title now needs four:

```dart
..orderBy([(t) => OrderingTerm.desc(t.pinned), ..._termsFor(order)])
```

That is also the shape a sort *direction* would need later — it would flip
`title_folded ASC` and nothing else, since pinned-first, untitled-last and the
tie-breaks are bucketing rather than the alphabet. No direction is added here.

**Shapes rejected**

| shape | why not |
|---|---|
| sort in Dart through `compareNames` | one rule and no derived data, but it moves the ordering out of SQL for one of three orders and forecloses ever paginating the query. With no migration to pay for, the column costs less |
| a custom SQLite collation | registration would have to happen on every connection — `_openConnection` **and** every `NativeDatabase.memory()` in the suite — and a test that forgets gets a wrong order rather than an error |
| a `GENERATED ALWAYS AS` column | SQLite cannot compute the fold; it has no such function and generated columns cannot call a registered one |
| fall back to the body when there is no title | the first words of a body change constantly, so a note would move around the alphabet as it is edited — including when `F009` reorders a checklist. Rejected with the user on 2026-08-19 |
| `ä` → `ae` (DIN 5007-2) | the code, `labels.md` and the label lists commit to DIN 5007-1; changing it moves labels too and wants an ADR |

## Files to Modify

| File | Why |
|---|---|
| `frontend/lib/core/util/name_order.dart` | `_fold` → public `foldName`, with the doc saying it is a stored sort key and not an equality test |
| `frontend/lib/notes/data/notes_table.dart` | `titleFolded` column, no default, documented as local and derived like `documents.preview` |
| `frontend/lib/notes/data/note_repository.dart` | write the fold at `insert`, `update`, `replace`; replace the title ordering arm with the four terms |
| `frontend/lib/_gen/database/app_database.g.dart` | regenerated |
| `frontend/test/notes/note_service_test.dart` | the ordering tests, and the fold-per-write-path tests |
| `frontend/test/core/name_order_test.dart` | direct cases for `foldName` |
| `frontend/test/core/transactor_test.dart`, `frontend/test/database/app_database_test.dart`, `frontend/test/notes/label_service_test.dart`, `frontend/test/notes/note_document_test.dart`, `frontend/test/sync/snapshot_queue_test.dart`, `frontend/test/sync/sync_engine_test.dart` | 14 seed sites gain `titleFolded:`; `''` wherever the seed sets no title |
| `frontend/doc/architecture/labels.md` | the trap says `NoteSortOrder.title` still does not fold — it now does, through a stored column. Rewrite that paragraph |
| `frontend/doc/architecture/persistence.md` | the `notes` row of the table list, and a paragraph beside `documents.preview` for the second derived local column |

## Task Checklist

1. `foldName` public in `name_order.dart`; existing callers unchanged.
2. Add `titleFolded` to `Notes`, no default. Run `build_runner`.
3. Fix the 14 test seed sites the compiler now rejects.
4. Write the fold at the three `NoteRepository` write paths.
5. Replace the title ordering arm with the four terms via `_termsFor`.
6. Tests: the five-title ordering assertion; untitled last, newest first;
   pinned still first; the fold stored by each of the three write paths;
   `foldName` cases.
7. Update `labels.md` and `persistence.md`.
8. Run the done gate.

## Boundaries

- **`NoteSnapshot` does not gain a field.** `title_folded` is derived and
  local, like `documents.preview`. It must not appear in `snapshot()`,
  in `replace`'s reading of a snapshot, or in any payload — no format
  generation is bumped (ADR-0026).
- **`compareNames`, `namesMatch` and `nameContains` keep their behaviour.**
  Only `_fold`'s visibility changes. `LabelIndex` is not touched: labels sort
  in Dart and go on doing so.
- **The fold rule itself does not change.** DIN 5007-1 stands; `ß` → `ss`
  stays.
- **`watchTrash` is not touched** — it has no title order.
- **No sort direction, and no new `NoteSortOrder` value.** `F026` owns manual
  ordering and `F055` owns persisting the choice.
- **No index on `title_folded`.** The query reads every note anyway; an index
  would be a claim about a query shape this task does not create.
- **Do not touch `_withLabels` or `_withLabelsAndPreview`.** The two joins are
  deliberately separate so the editor's `watchNote` does not re-run on every
  document write (`note_repository.dart:383-415`).
- **No `MigrationStrategy`.** The column folds into schema version 1.

## Definition of done

```sh
cd frontend && fvm dart run build_runner build --delete-conflicting-outputs
cd frontend && fvm dart format .
cd frontend && fvm flutter analyze                      # no issues
cd frontend && fvm flutter test                         # all green

# the raw title is no longer ordered by
grep -rn "OrderingTerm.asc(t.title)" frontend/lib       # returns nothing

# the derived column never reaches the wire
grep -rni "folded" frontend/lib/notes/domain/note_snapshot.dart   # nothing
grep -rni "folded" frontend/lib/sync                              # nothing
```

## Risks

| Risk | What would show it |
|---|---|
| A future write path sets a title and forgets the fold, leaving a note filed under its old name | the required column catches an `insert` at compile time but **not** an `update`, which builds an all-optional `NotesCompanion`. The per-write-path tests are the guard; keep them naming the path, not the method |
| `foldName` changes one day (it already changed once, for `ß`) and every stored row is stale | nothing shows it at runtime — the list is simply wrong. Say so where the column is documented: changing the fold means backfilling `title_folded` |
| A whitespace-only title folds to `'   '`, not `''`, so a card that renders blank sorts at the head of the *titled* run | cosmetic and rare; left alone deliberately rather than trimming, because `name_order.dart` does not trim and a rule that disagreed with itself is what that module exists to avoid |
| `OrderingTerm.asc` over an `Expression<bool>` is not a shape used anywhere in this codebase yet | it is ordinary SQLite (`0` before `1`), and the ordering test asserts it directly. If drift rejects the expression, `CustomExpression` is the fallback |
