# Plan

## Analysis

**Where the order is decided.** `NoteRepository.watchNotes`
(`frontend/lib/notes/data/note_repository.dart:33-46`) always orders by
`pinned DESC` and then splices in `_termsFor(order)` (`:437-448`), which
`B008` left as a term *list* per order for exactly this task:

```dart
NoteSortOrder.lastEdited  => [updatedAt DESC]
NoteSortOrder.dateCreated => [createdAt DESC]
NoteSortOrder.title       => [titleFolded = '' ASC,   // bucket
                              titleFolded      ASC,   // the alphabet
                              updatedAt       DESC,   // the tail's residual
                              id               ASC]   // total order
```

Exactly one term per order is the axis the order names. Everything else is
bucketing or a tie-break, and a direction must not reach it.

**Where the choice is held.** `NotesListState.sortOrder` (freezed,
`notes_list_state.dart:33`), seeded `lastEdited` in the cubit's constructor
(`notes_list_cubit.dart:36`) and changed by `setSortOrder`
(`:205-209`), which emits and re-subscribes — a drift stream carries its
`ORDER BY`, so a new order needs a new subscription. A direction is the
same: it changes the query, not the list in memory.

**Where the control is.** `showSortOrderSheet`
(`widgets/sort_order_sheet.dart`) is a stateless function returning
`Future<NoteSortOrder?>`: a `RadioListTile` per value, each popping with its
own value. Its one caller is the app bar's `onSelectOrder`
(`notes_list_screen.dart:355-360`), which calls `setSortOrder` when the
result is not null. The trigger is the search bar's `Icons.sort` button,
`tooltip: 'Sort order'` (`widgets/notes_search_bar.dart:56-60`).

**Nothing else reads the order.** `watchNotes` has two callers in `lib`
(the service pass-through at `note_service.dart:127-130` and the cubit); the
25 further calls are tests, all of which take the default. A direction
parameter with a default therefore compiles everywhere untouched.

**Persistence is not here.** `SettingsService` mints no record on a read,
which is why the order is going into the settings record through `F055` and
not through this task. This task touches no settings file, no
`SettingsSnapshot`, and no payload — so no format generation moves
(ADR-0026).

**`F026` is not landed.** `NoteSortOrder` has three values today. `F026`
(v1) adds `manual`; this task is v2, so it may or may not be there when this
runs. The rule is decided either way — manual gets no direction — and the
checklist has a step for it that is a no-op if the value does not exist.

## Implementation Strategy

**One enum, one axis term, one arrow.**

1. **`NoteSortDirection`** — a new domain enum, `ascending` and
   `descending`, meaning what SQL means by them: ascending is oldest-first
   on a timestamp and A→Z on a folded title. Its own file
   (`domain/note_sort_direction.dart`), so `note_sort_order.dart` can import
   it and there is no cycle.
2. **`NoteSortOrder` gains two members**, beside the `label` it already
   carries for the picker:
   - `naturalDirection` — `descending` for both dates, `ascending` for
     title. This is what the list already does today, named.
   - `directionLabel(NoteSortDirection)` — `'A to Z'` / `'Z to A'` for
     title, `'oldest first'` / `'newest first'` for both dates. The sheet
     puts `'Sort '` in front of it for the arrow's tooltip.
3. **`_termsFor(order, direction)`** maps the direction to one
   `OrderingMode` and applies it to the axis term only:

   ```dart
   final mode = switch (direction) {
     NoteSortDirection.ascending => OrderingMode.asc,
     NoteSortDirection.descending => OrderingMode.desc,
   };
   ```

   `lastEdited` and `dateCreated` become a single term in `mode`. `title`
   keeps its four terms with only `titleFolded` in `mode`; the bucket, the
   tail's `updatedAt DESC` and `id ASC` stay literal. The doc comment says
   why, because the code cannot: the other three terms look flippable and
   are not.
4. **`watchNotes` gains `NoteSortDirection direction`** with a default of
   `NoteSortOrder.lastEdited.naturalDirection`'s value —
   `NoteSortDirection.descending` — on the repository and the service, so
   every existing caller and test is unchanged.
5. **`NotesListState` gains `required NoteSortDirection sortDirection`**,
   seeded `NoteSortOrder.lastEdited.naturalDirection` in the cubit.
   `setSortOrder(order, direction)` takes both, returns early only when
   *both* are unchanged, and re-subscribes.
6. **The sheet returns both.** `showSortOrderSheet` becomes
   `Future<({NoteSortOrder order, NoteSortDirection direction})?>` — a
   record, as `KeyringVault.create` and `CryptoSuite` already use for a pair
   that needs no identity. It stays stateless and one-tap:

   ```text
   tap an unselected row  → (that order, its naturalDirection)
   tap the selected row   → (same order, the other direction)
   tap the selected row's arrow → the same thing
   ```

   The selected row carries `Icons.arrow_upward` / `Icons.arrow_downward`
   as its `secondary`, wrapped in an `IconButton` whose tooltip is
   `'Sort ${order.directionLabel(flipped)}'`. Unselected rows carry no
   arrow: an arrow on a row that is not in force states a direction the list
   is not running in.
7. **The screen** passes `state.sortDirection` in as `selected` alongside
   the order, and hands both back to the cubit.

**Shapes rejected**

| shape | why not |
|---|---|
| a `bool reversed` on the state | it is only readable against a natural direction the reader has to remember; `ascending`/`descending` says what the SQL says |
| a `NoteOrdering` value object wrapping the pair | a class, an `==`, a `hashCode` and a file, to carry two enums across two call sites that already name both |
| carrying the direction across an order change | picking "Date created" would quietly mean oldest-first because the title before it was reversed. Rejected with the user on 2026-08-19 |
| a second radio group, or a segmented toggle in the header | both make picking an order two taps and force per-order wording into the sheet; rejected with the user on 2026-08-19 |
| flipping the whole term list | it moves the pinned section, and hands "Z→A" back as a screen of untitled notes. `B008` recorded why each of the other terms does not flip |
| persisting the direction here | `F055` owns the settings record; a second task writing that field is two half-decisions. Confirmed with the user on 2026-08-19 |

## Files to Modify

| File | Why |
|---|---|
| `frontend/lib/notes/domain/note_sort_direction.dart` | new: the enum, documented as SQL's sense of the words |
| `frontend/lib/notes/domain/note_sort_order.dart` | `naturalDirection` and `directionLabel`, beside the existing `label` |
| `frontend/lib/notes/data/note_repository.dart` | `watchNotes` takes a direction; `_termsFor` applies it to the axis term only, with the comment saying which term that is |
| `frontend/lib/notes/domain/note_service.dart` | pass the direction through |
| `frontend/lib/notes/presentation/notes_list/notes_list_state.dart` | `sortDirection` |
| `frontend/lib/_gen/notes/presentation/notes_list/notes_list_state.freezed.dart` | regenerated |
| `frontend/lib/notes/presentation/notes_list/notes_list_cubit.dart` | seed it; `setSortOrder` takes both and re-subscribes |
| `frontend/lib/notes/presentation/notes_list/widgets/sort_order_sheet.dart` | returns the pair; the arrow on the selected row |
| `frontend/lib/notes/presentation/notes_list/notes_list_screen.dart` | hand the sheet the current pair and the result to the cubit |
| `frontend/test/notes/note_service_test.dart` | both directions of all three orders; the title buckets under `descending` |
| `frontend/test/notes/notes_list_state_test.dart` | the one state builder gains the field |
| `frontend/test/notes/notes_list_screen_test.dart` | the sheet drives the real list: flip from the selected row, pick another order and get its natural direction |
| `frontend/doc/architecture/notes-list.md` | the section stating that a reversal flips one term, with the trap block binding the repository and the enum |

## Task Checklist

1. `NoteSortDirection` in its own domain file.
2. `naturalDirection` and `directionLabel` on `NoteSortOrder`.
3. `_termsFor(order, direction)`; `watchNotes` on the repository and the
   service take a defaulted `direction`.
4. `sortDirection` on `NotesListState`; run `build_runner`; fix the state
   builder in `notes_list_state_test.dart`.
5. Cubit: seed the natural direction, `setSortOrder(order, direction)`,
   re-subscribe unless both are unchanged.
6. Sheet: return the pair, arrow on the selected row, tooltip from
   `directionLabel`. Screen: pass both ways.
7. **If `NoteSortOrder.manual` exists by now** (`F026` landed): it takes no
   arrow, its `_termsFor` arm ignores the direction, and a test says so. If
   it does not exist, skip this step — do not build the exclusion for a
   value that is not there.
8. Tests: last edited and date created in both directions; title A→Z and
   Z→A over the same seeded notes, asserting pinned first and the untitled
   tail unmoved and still newest-first in both; the widget test for the
   sheet's two taps.
9. The `notes-list.md` section.
10. Run the done gate.

## Boundaries

- **No settings, no payload, no format generation.** `SettingsSnapshot`,
  `ClientSettings`, `settings_table.dart` and everything under
  `frontend/lib/sync/` are untouched. The direction lives in
  `NotesListState` for the session and is gone on restart — that is the
  decision, not an oversight, and `F055` is where it stops being true.
- **Only the axis term flips.** `OrderingTerm.desc(t.pinned)` in
  `watchNotes`, `titleFolded = '' ASC`, the tail's `updatedAt DESC` and
  `id ASC` are literal in every direction. A test asserts each.
- **`watchTrash` is not touched** — it has one order and offers no choice.
- **No new `NoteSortOrder` value, and no manual order.** `F026` owns that.
- **`foldName`, `title_folded` and the fold rule do not change.** This task
  reads the column `B008` filled; it does not rewrite it.
- **Do not touch `_withLabels` or `_withLabelsAndPreview`.** The two joins
  are deliberately separate so the editor's `watchNote` does not re-run on
  every document write (`note_repository.dart:383-415`).
- **The column-count toggle is not this control.** It sits next to the sort
  button in the same search bar and stays a device view control
  (`F055` records why).
- **No index on `title_folded`.** Reversing a scan is still a scan; an index
  would be a claim about a query shape this task does not create.

## Definition of done

```sh
cd frontend && fvm dart run build_runner build --delete-conflicting-outputs
cd frontend && fvm dart format .
cd frontend && fvm flutter analyze          # no issues
cd frontend && fvm flutter test             # all green

# the direction never reaches the settings record or the wire
grep -rni "direction" frontend/lib/settings frontend/lib/sync   # nothing

# the pinned term is still literal, in every direction
grep -n "OrderingTerm.desc(t.pinned)" frontend/lib/notes/data/note_repository.dart
```

## Risks

| Risk | What would show it |
|---|---|
| The direction is applied to the whole title term list, so Z→A leads with the untitled notes and the pinned section inverts | nothing throws; the list is simply wrong. The bucket assertions in both directions are the guard, and they must assert positions, not just membership |
| Two notes tie on `updated_at` or `created_at` and the date orders have no tie-break — reversing then swaps them between emissions | the direction tests must seed distinct timestamps, as the existing last-edited test already does and says why. Adding an `id` tie-break to the date orders is out of scope: it is `B008`'s reasoning applied to a query nobody has complained about |
| The sheet's selected row now does two things — pick and flip — and a user who taps it meaning "confirm" gets a reversal | it is the Android Files pattern and the arrow states the current direction, but nobody has watched a user do it. If it reads wrong, the fallback is the second radio group and the sheet's return type does not change |
| `F026` lands first and `manual` silently gains an arrow that orders by rank DESC | step 7. Without it, the sheet offers a reversal of a hand-made order |
