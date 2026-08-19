# Result

## Commit

```
fix(notes): file a title where a reader looks for it

The notes list ordered by the raw `title` column, and SQLite's BINARY
collation gets two things wrong at once: every lowercase-initial title
landed after every uppercase one, and every accented one after `z` --
Ärzte filed after Zoo. NOCASE folds A-Z only and there is no ICU here,
so the rule the label lists already sort by is stored on the row
instead: `notes.title_folded`, written by `foldName` wherever a title
is written, and ordered by in SQL.

Untitled notes bucket last under that order, newest edited first, with
the id breaking a shared `updatedAt` second so nothing swaps between
emissions. Nothing changes on the wire: the column is derived and
local, like `documents.preview`, and no payload format is bumped.

Closes B008
```

## Summary

`NoteSortOrder.title` was the one alphabetical list in the client that did
not go through `core/util/name_order.dart`, because a Dart comparator
cannot be handed to a drift `orderBy`. The fold is now stored on the row —
`notes.title_folded` — so SQL can order by the same rule the label lists
compare by, and the query keeps its ordering.

Where to look: `_termsFor` in `note_repository.dart` is the new order, four
terms for title and one each for the other two. The three write paths beside
it are what keep the column true, and `notes_table.dart` gives the column no
default so two of those three are the compiler's problem rather than a
reviewer's.

## Changes

| File | What it now does |
|---|---|
| `frontend/lib/core/util/name_order.dart` | `_fold` is public `foldName`; its doc says it is a stored sort key, and that ordering in memory is still `compareNames` and sameness still `namesMatch`. The three existing callers are unchanged |
| `frontend/lib/notes/data/notes_table.dart` | `titleFolded`, no default — so `NotesCompanion.insert` requires it. Documented as derived and local like `documents.preview`, and as needing a backfill if the fold ever changes |
| `frontend/lib/notes/data/note_repository.dart` | writes `foldName(title)` at `insert`, `update` and `replace`; `_termsFor` replaces the single ordering term with a list, and title orders by `title_folded = ''`, `title_folded`, `updatedAt DESC`, `id` |
| `frontend/lib/_gen/database/app_database.g.dart` | regenerated (gitignored, so not in the diff) |
| `frontend/test/core/name_order_test.dart` | `foldName` directly: the fold, `ß`, the empty key, and that whitespace is not trimmed |
| `frontend/test/notes/note_service_test.dart` | the title order (fold, untitled tail, the tie-break, pinned still first) and the stored fold per write path, including that an edit which is not a retitle leaves it alone |
| 7 test files, 14 seed sites | `titleFolded:` added — `''` where the seed sets no title |
| `frontend/doc/architecture/labels.md` | the trap no longer says the notes list does not fold; it says how it reaches the same rule, and that changing the fold means a backfill |
| `frontend/doc/architecture/persistence.md` | the `notes` table row, and a paragraph for the second derived local column: why it is stored, why it has no default, and that `update` is the writer the compiler cannot catch |

## Tests

```sh
cd frontend && fvm dart run build_runner build   # 299 outputs
cd frontend && fvm dart format .                 # 258 files, 0 changed
cd frontend && fvm flutter analyze               # No issues found
cd frontend && fvm flutter test                  # 1257 passed, 0 failed
```

The three greps in the done gate all return nothing: no
`OrderingTerm.asc(t.title)` in `lib`, and no `folded` in
`note_snapshot.dart` or anywhere under `lib/sync`.

Checked by hand: the title arm was reverted to the raw column and the new
tests re-run against it. They returned `Apfel, Zebra, Zoo, apple, Ärzte`
and failed — the tests bite on the bug they describe rather than on the
implementation.

Not run: `tool/golden_path_check.py`, which needs a device and a running
backend. It was read and needs no change — it names the columns it reads
and asserts nothing about the table's shape.

## Documentation

Updated: the `labels.md` trap that said this list does not fold, and
`persistence.md`, which now carries the second derived local column beside
`documents.preview`.

Left alone deliberately:

- **No ADR.** The decisions here were the plan's, and `foldName` is DIN
  5007-1 because `name_order.dart` already was — nothing new was settled
  with the user during execution.
- **`notes-list.md`** describes the list's layout and grouping, not its
  sort orders; nothing on that page became untrue.
- **`golden_path_check.py`** — see above.

## Follow-up

- **A sort direction** would flip `title_folded ASC` and nothing else: the
  pinned term, the untitled bucket and the tie-breaks are bucketing rather
  than the alphabet. `_termsFor` already has the shape for it. Not in scope
  here, and no task exists for it.
- **A whitespace-only title** folds to `'   '` rather than `''`, so a card
  that renders blank sorts at the head of the titled run. Deliberate:
  `name_order.dart` does not trim, and a rule that disagreed with itself is
  what that module exists to avoid. Worth a task only if the editor ever
  starts accepting one.
- **`title_folded` has no index**, as the plan required. If the notes query
  is ever paginated, that is where to revisit it.
