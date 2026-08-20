# Result

## Commit

```
feat(notes): let the notes be put in an order of your own

The rank machinery had no writer. `rank`, `rankBetween` and the
payload's field were all built and nothing set any of them, so the
list offered three orders and none of them was the user's.

Hold a card, keep holding, move it: multi-select ends, the card
follows the finger, the others move aside to show where it would
land, and the list scrolls at its edges. The drop writes one rank
between the two notes it came to rest between -- one row and one
record, never a renumbering pass.

Every note now has a rank, minted at the top of the account when it
is created; conflict copies and copies restored after a deletion
elsewhere go to the same place, because `resolveDeleted` has no
original left for one to sit beside. The column, the domain model
and the payload field are all required, and a note payload without
one is held rather than given a position nobody chose. No
generation bump: there is no data to be compatible with, and a
decoder that filled the field in would be the compatibility rung
this deliberately does not have.

Manual is first in the sort sheet and is what the app starts on. It
is the one order the direction F059 added does not reach --
reversing an arrangement somebody made by hand has nothing to mean
-- so that row carries no arrow and the query drops the direction
it is handed.

ADR-0015's rebalance said it holds the account's advisory lock. The
purge endpoint does take one, but it is `pg_advisory_xact_lock` and
no client can hold it across the push-then-purge. The wording is
corrected; nothing is built.

Closes F026
```

## Summary

Four layers, each usable before the one above it.

- **The rank is required.** `notes.rank` loses `.nullable()`, which makes it
  a required argument of `NotesCompanion.insert`; `Note.rank` and
  `NoteSnapshot.rank` are non-nullable, `toJson` always writes the field and
  `fromJson` refuses a payload without one. No `??` anywhere above the
  column — a required field a reader quietly substitutes for is not a
  required field.
- **Minting and the query.** `NoteService._mintTopRank()` is
  `rankBetween(null, await NoteRepository.lowestRank())`, called inside the
  transaction that inserts, and it is the one mint: `createNote` and
  `_writeConflictCopy` both use it. `_termsFor(manual)` is `rank ASC, id ASC`.
- **Geometry.** `MasonryLayout.insertionIndexAt(Offset)` — the method
  `notes-list.md` had reserved — and `layout/note_reorder_drag.dart`, the
  drag as an immutable value: the captured anchor, the preview order, the
  neighbours' ranks, and the conversion between the two index spaces.
- **The drag.** `NoteCard` gains `onPressMove` and `onPressEnd` on the
  recognizer `F023` left half-used; `_NotesMasonry` runs the session, the
  overlay, the auto-scroller and the drop.

Two things went differently from the plan, both in `40-log.md`:

- **The dragged card cannot leave the tree.** The plan's empty tile disposes
  the recognizer the gesture is running on, so the drop is never reported.
  It stays in its tile at `Opacity(opacity: 0)` instead, and that is a trap
  in `notes-list.md` — the empty box is the obvious build and the failure
  names nothing.
- **`_termsFor` takes a direction now**, which the plan predates. Manual
  ignores it and `NoteSortOrder.reversible` is the one rule the sheet and
  the query both read. This is the exclusion `F059` recorded as owed here,
  and the user asked for it with the task.

## Changes

| File | What it now does |
|---|---|
| `frontend/lib/notes/data/notes_table.dart` | `rank` is `text()`, not nullable; the doc says what mints it |
| `frontend/lib/notes/domain/note.dart` | `required String rank` — the list reads its neighbours off what it holds |
| `frontend/lib/notes/domain/note_snapshot.dart` | required in both directions; `_requiredRank` throws `FormatException` |
| `frontend/lib/notes/data/note_repository.dart` | writes the rank on insert, reads it in `_toNote`; `lowestRank()`, `setRank()`; the `manual` terms and why the direction reaches none of them |
| `frontend/lib/notes/domain/note_service.dart` | `_mintTopRank()`; `createNote` and `_writeConflictCopy` mint; `setRank` funnels the drop |
| `frontend/lib/notes/domain/note_sort_order.dart` | `manual` first; `reversible`; `directionLabel` is nullable and manual has none |
| `frontend/lib/notes/presentation/notes_list/notes_list_cubit.dart` | starts on manual; `moveNote(noteId, rank)` through `_act` |
| `.../notes_list/widgets/sort_order_sheet.dart` | the manual row gets no arrow and is not `toggleable` |
| `.../notes_list/layout/masonry_layout.dart` | `insertionIndexAt(Offset)`: containment, else nearest centre, then which half |
| `.../notes_list/layout/note_reorder_drag.dart` | new: the anchor, the preview order, the neighbours, and both index spaces |
| `.../notes_list/widgets/settling_card.dart` | new: draws a card at its old place and tweens it home; picks up an interrupted settle |
| `.../notes_list/widgets/note_card.dart` | `onPressMove` (with its own global rect) and `onPressEnd`, null where nothing reorders |
| `.../notes_list/notes_list_screen.dart` | `_NotesBody` decides whether the view reorders; `_NotesMasonry` runs the drag, the overlay, the auto-scroller and the drop |
| `frontend/tool/golden_path_check.py` | reads `rank` beside the note's other columns and asserts the created note has one |
| `doc/adr/0015-ordering-via-rank-strings.md` | the rebalance's account of the lock; `built_note` now names the rebalance as the missing part; two more `binds` |
| `doc/adr/0031-…-own-layout.md` | the reordering it deferred to is now `insertionIndexAt` |
| `doc/adr/README.md`, `doc/prototype.md` | the index line and the product checklist |
| `doc/architecture/records.md` | Ordering: required, what generation 1 means, and why ties are possible |
| `doc/architecture/scope-and-limits.md`, `frontend/doc/architecture/scope-and-limits.md` | ordering is built; the rebalance is what is left |
| `frontend/doc/architecture/notes-list.md` | a section on the drag, three new traps, and the recognizer trap rewritten now that all of it is used |

## Tests

The plan's done gate, from `frontend/` unless stated:

| Check | Result |
|---|---|
| `fvm dart run build_runner build --delete-conflicting-outputs` | 133 outputs, clean |
| `fvm dart format .` | 266 files, 1 changed |
| `fvm flutter analyze` | No issues found |
| `fvm flutter test` | 1321 pass, 0 fail, 11 skipped |
| `cairn arch check` | no findings |
| `cairn adr check` | no findings |
| `grep -rn "rank" lib --include=*.dart \| grep -v _gen \| grep "??"` | nothing |
| `grep -n "nullable()" lib/notes/data/notes_table.dart \| grep rank` | nothing |
| `grep -rn "setRank\|rankBetween" lib --include=*.dart \| grep -v _gen` | the five files the gate names, plus one doc-comment mention in `note_reorder_drag.dart` |

The eleven skips are `test/integration/live_backend_sync_test.dart`, which
skips itself when no backend answers on `:8080`. None was reached by this
change.

### What is new

- **`note_service_test.dart`** — a group of seven: every note minted at the
  top; a mint that clears archived and trashed notes too, not just the
  visible ones; a conflict copy minted at the top with the forked payload's
  rank overwritten; a drop that writes one rank and leaves both neighbours
  literally unchanged; a drop that queues one record and no other; and two
  notes sharing a rank ordered by id.
- **`payload_format_test.dart`** — a rank missing is refused, a rank that is
  not a string is refused, and a note this build writes always carries one.
  Beside the colour cases deliberately: the two fields read absence in
  opposite ways and that is the point of both.
- **`masonry_layout_test.dart`** — nine for `insertionIndexAt`: both halves
  of a card, the centre line itself, a point in a masonry's real gap, past
  the end, before the start, two cards at the same height, the empty layout,
  and a property sweep asserting every answer is in `0..cardCount`.
- **`note_reorder_drag_test.dart`** — new: the preview order both
  directions, a target either side of the note reading as no movement,
  neighbours at both ends and in a section of one, and the pointer mapping
  with and without a scroll delta.
- **`notes_list_screen_test.dart`** — ten driving the real gesture: a card
  dropped past the last one stays there, the drop writes exactly one rank,
  the others move aside while the finger is down, multi-select ends as the
  drag takes over, a drag ending where it began writes nothing, a long press
  alone still selects, and the four views that say whether a drag is offered
  at all. Plus two for the sheet: the manual row carries no arrow, and
  tapping it while it is in force changes nothing.

Both "the order holds" tests assert **after** the query has come back, and
the rank assertions read the row rather than the screen. That is not a
detail: the drop holds its preview until the stream catches up, so a screen
assertion alone passes whether or not anything was written — which it did,
once, before the rank test caught it (`40-log.md`).

### Not run

**Nothing was checked on a device.** The plan's done gate asks for the
gesture by hand — long-press a card, move it, watch the others move aside
and the list scroll at its edges, drop it, re-open the app — and for the
same press in the archive and under "Title". That needs a connected device
and was not available here. The widget tests drive the same gesture through
the real screen, but two things they cannot speak for:

- **the settle animation inside a `SliverGrid` tile**, which the plan named
  as its one unverified mechanism. It runs in the tests and nothing draws on
  top of anything, but "reads as intentional" is a judgement about a moving
  picture.
- **the edge auto-scroll**, which needs a list longer than the viewport and
  a finger held at its edge.

`golden_path_check.py` was updated for the schema change and not run: it
needs a device and a running backend too.

## Documentation

Written down where the next reader will look:

- **`frontend/doc/architecture/notes-list.md`** — a new section, "Dragging a
  note into a new position", and three new traps: *the dragged card stays in
  the tree, unpainted*; *a drop between two notes that share a rank lands
  beside them*; *the drag's anchor is captured once, not derived per frame*.
  The existing "only half of it is used" trap is now about all of it, and
  the order section names manual and why a direction does not reach it.
- **`doc/architecture/records.md`** — that `rank` is required, that
  generation 1 means a payload carrying one, and why two notes may share one.
- **ADR-0015** — the rebalance's account of the lock, and a `built_note`
  that names the rebalance rather than the UI as what is missing.

**No new ADR.** Everything settled here was settled with the user during
preparation and is in the task; the one correction that outlives it went
into the record it corrects.

Deliberately left alone: `doc/security.md`, `doc/encryption.md` and the
backend docs. No wire field moved that the server can see, no endpoint
changed, and the server still stores an opaque blob.

## Follow-up

- **The rebalance is still unbuilt and now has nowhere to be found.** It was
  the named missing half of ADR-0015 and it still is; there is no task for
  it. Rank strings grow about a character every fourth insertion, so it
  becomes worth doing at some volume nobody has measured.
- **There is no reordering without a drag.** No keyboard path, no
  screen-reader path, and no task — out of scope by the plan, and worth one.
- **`F055` carries a third field now.** It persists the sort order and has
  to carry the direction; the default it restores to is manual, which is
  this task's, and a stored order of "manual" has no direction to store.
- **Checkbox items still do not reorder.** `doc/prototype.md` now says so
  separately, since the notes half of that line is done.
- **A drag while a multi-note selection is up drops the selection.** That is
  what the interaction says — the drag takes over from the press — but it
  means a user who has selected five notes and then presses a sixth to drag
  it loses the five. Nobody has watched that happen.
