# Result

## Commit

```
feat(notes): let the chosen order run the other way

Title ran A to Z and nothing offered Z to A; the two date orders ran
newest first and nothing offered oldest. The direction is now the
user's, on all three, from the row already in force in the sort sheet.

A direction reverses exactly one ordering term -- the axis the order is
named after. The pinned section, the bucket that keeps untitled notes
last, the tail's residual order and the id tie-break stay literal in
every direction, because flipping them answers "reverse the titles"
with a screen of notes that have none.

The sheet stays a radio list and stays one tap: another row picks that
order at its natural direction, the selected row flips. The direction
lives on NotesListState for the session, as the order already does.

Closes F059
```

## Summary

`NoteSortDirection` is a new domain enum meaning what SQL means by
ascending and descending. `NoteSortOrder` gained `naturalDirection` — the
way each order already ran — and `directionLabel`, which is what the
sheet's arrow is called in the order's own words.

The reviewer's two questions are answered in one place each:

- **which term a direction may reach** — `_termsFor(order, direction)` in
  `note_repository.dart`, with the four terms it must not reach named in
  the doc comment above it and in `notes-list.md`
- **what the sheet hands back** — `showSortOrderSheet` returns
  `({NoteSortOrder order, NoteSortDirection direction})`, and the two taps
  that produce it are the only branch in the file

One thing was decided against the plan: `watchNotes`'s `direction` is
**nullable and unset by default**, resolving to `order.naturalDirection`,
rather than defaulting to the constant `descending` the plan named. A flat
`descending` turns every existing `watchNotes(order: title)` call — the
list's own, and the title tests — into a Z-to-A query without anybody
writing that. There is no single direction natural to all three orders, so
the default cannot be a constant. `40-log.md` carries the reasoning.

Nothing about the settings record, the settings payload or its format
generation was touched; the direction is gone on restart, which is `F055`'s
to change.

## Changes

| File | What it now does |
|---|---|
| `frontend/lib/notes/domain/note_sort_direction.dart` | new: `ascending`/`descending` in SQL's sense, and `flipped` |
| `frontend/lib/notes/domain/note_sort_order.dart` | `naturalDirection` per order, and `directionLabel` for the arrow |
| `frontend/lib/notes/data/note_repository.dart` | `watchNotes` takes an optional direction; `_termsFor` applies it to the axis term only, and says which four it does not |
| `frontend/lib/notes/domain/note_service.dart` | passes the direction through |
| `frontend/lib/notes/presentation/notes_list/notes_list_state.dart` | carries `sortDirection` |
| `frontend/lib/notes/presentation/notes_list/notes_list_cubit.dart` | seeds the natural direction; `setSortOrder(order, direction)` re-subscribes unless both are unchanged |
| `frontend/lib/notes/presentation/notes_list/widgets/sort_order_sheet.dart` | returns the pair; the row in force carries an arrow and is `toggleable`, so tapping it reports a flip |
| `frontend/lib/notes/presentation/notes_list/notes_list_screen.dart` | hands the sheet the current pair and the result to the cubit |
| `frontend/doc/architecture/notes-list.md` | a section on the order and its direction, and the trap for the four terms that do not flip |
| `frontend/test/notes/note_service_test.dart` | both directions of all three orders, and the title buckets by position |
| `frontend/test/notes/notes_list_screen_test.dart` | the sheet's two taps, the arrow, and that only one row has one |
| `frontend/test/notes/notes_list_state_test.dart` | the state builder carries the field |

## Tests

The plan's done gate, all from `frontend/`:

| Check | Result |
|---|---|
| `fvm dart run build_runner build --delete-conflicting-outputs` | 267 outputs, clean |
| `fvm dart format .` | 3 files changed |
| `fvm flutter analyze` | No issues found |
| `fvm flutter test` | 1260 pass, 11 fail — all 11 in `test/integration/live_backend_sync_test.dart`, and failing the same way on an unmodified tree |
| `grep -rn "NoteSortDirection\|sortDirection" lib/settings lib/sync` | nothing |
| `grep -n "OrderingTerm.desc(t.pinned)" lib/notes/data/note_repository.dart` | one hit, still literal |

### The eleven failures are not this change

`test/integration/live_backend_sync_test.dart` fails eleven times with
`ApiException(401): request to /account/key-material failed with 401`. Those
tests skip themselves when the backend is unreachable, and a backend *is*
reachable on this machine — one whose account state they cannot authenticate
against, so they run and fail rather than skipping.

Checked rather than assumed: the working tree was stashed, `build_runner`
re-run, and that file run against the unmodified tree. Same eleven failures,
same 401. Every other suite passes — `test/notes`, `test/settings`,
`test/sync`, `test/auth`, `test/core` are 1248 green together, and the file
is untouched by this change.

The gate's own `grep -rni "direction" frontend/lib/settings frontend/lib/sync`
returns 25 pre-existing hits — "in both directions", "that indirection" —
because it greps an English word. None of those files is in the diff. The
sharper grep above is what was run instead.

Nine tests are new:

- **`note_service_test.dart`** — last edited and date created each reversed,
  over a pair whose creation order is the reverse of its edit order, so a
  direction reaching the other column would show; title A to Z and Z to A
  over the same five notes, asserted by position, with the pinned note first
  and the untitled pair still the tail and still newest first; and every
  order left unqualified running the way it always did.
- **`notes_list_screen_test.dart`** — four widget tests driving the real
  list through the sheet: another row picks its natural direction, the row
  in force flips, its arrow does the same, and no other row has one.

The Z-to-A test was mutation-checked: flipping all four title terms rather
than the one makes it fail, which is what the position assertions are for.

Nothing was checked by hand or on a device; this change adds no path
`tool/golden_path_check.py` covers.

## Documentation

- `frontend/doc/architecture/notes-list.md` — new section "The order the
  list runs in, and which way", holding the trap "A direction reverses one
  ordering term, and the four beside it are not it", bound to
  `note_repository.dart` and `note_sort_direction.dart`.
- No ADR. Everything settled here was settled with the user during
  preparation and is recorded in the task; nothing about it reaches past
  the notes list.
- Deliberately left alone: `doc/security.md`, `doc/encryption.md` and
  everything under `doc/architecture/` at the repo root — no record, no
  payload and no wire field moved.

## Follow-up

- **`F055` has to carry the direction.** It persists the order into the
  settings record; the direction is beside it on `NotesListState` and will
  have to travel with it, or the account will remember an order and forget
  which way it ran.
- **`F026` still owes the exclusion.** `NoteSortOrder.manual` does not
  exist yet, so nothing was built for it. When it lands it takes no arrow
  and its `_termsFor` arm ignores the direction: reversing an order the
  user dragged by hand has nothing to mean.
- **The two date orders still have no tie-break.** Two notes sharing a
  stamp to the second are free to swap between emissions, in either
  direction. Untouched deliberately — it is `B008`'s reasoning applied to a
  query nobody has complained about — and the new tests seed distinct
  stamps rather than papering over it.
- **Nobody has watched a user tap the selected row.** It is the Android
  Files pattern and the arrow states the direction in force, but if it
  reads as "confirm" rather than "flip", the fallback is a second radio
  group and the sheet's return type does not change.
