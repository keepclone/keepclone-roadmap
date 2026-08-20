# Plan

## Analysis

What is built today, and what it leaves for this task.

```yaml
rank_column:
  where: frontend/lib/notes/data/notes_table.dart
  state: "text().nullable(); written only by replace() from a payload"
rank_between:
  where: frontend/lib/core/util/rank_between.dart
  state: "complete, tested (test/core/rank_between_test.dart), called by
          nothing. Its null bounds -- insert first, insert last -- are
          already covered there, including a property test that inserts at
          every position of a generated list."
payload:
  where: frontend/lib/notes/domain/note_snapshot.dart
  state: "String? rank; omitted from toJson when null; read with a
          nullable cast. Declared in NoteRecordHandler.payloadFields."
ordering:
  where: frontend/lib/notes/data/note_repository.dart:_termsFor
  state: "three orders, pinned DESC ahead of all of them; title carries a
          four-term tail ending in id, the other two carry no tiebreak"
geometry:
  where: frontend/lib/notes/presentation/notes_list/layout/masonry_layout.dart
  state: "a pure value: rectOf(index), extent, minIndexAt/maxIndexAt. No
          point-to-index query yet -- notes-list.md names that as the
          method a drag would add."
gesture:
  where: frontend/lib/notes/presentation/notes_list/widgets/note_card.dart
  state: "a GestureDetector with onLongPressStart wired to selection. One
          LongPressGestureRecognizer for the whole onLongPress* family, so
          onLongPressMoveUpdate is a free callback on it (F023 left it so
          on purpose)."
sections:
  where: frontend/lib/notes/presentation/notes_list/notes_list_screen.dart
  state: "_NotesBody builds one _NotesMasonry per section, each with its
          own MasonryLayout over its own heights and its own index space."
conflict_copy:
  where: frontend/lib/notes/domain/note_service.dart:628
  state: "a copy is written 'deliberately unranked', with a comment
          arguing that two notes claiming one position is the ambiguity
          ranks exist to remove. That argument is now settled the other
          way: every note has a rank, so the copy mints one."
purge_endpoint:
  where: backend/.../sync/SyncService.kt:244
  state: "purgeSnapshots calls snapshots.lockAccount, which is
          pg_advisory_xact_lock -- held for that request's transaction and
          nothing longer. The ADR's wording is what is wrong, not the
          code."
```

**The payload generation does not move.** Requiring `rank` breaks decoding
of a generation-1 payload that lacks it, which ADR-0026 §5 would ordinarily
answer with a bump. It does not here, and the reason is ADR-0026's own: there
is no production data, so there is no absent-field generation to
grandfather, and a generation-1 decoder that filled the field in would be
exactly the compatibility rung the acceptance criteria forbid. Generation 1
is corrected to mean "a note payload carries a rank"; a payload without one
is malformed and is held (ADR-0024). Say so in `records.md`; do not add a
second decoder.

## Implementation Strategy

Four layers, bottom up. Each is usable before the one above it exists.

### 1. The rank becomes required

`notes.rank` loses `.nullable()`, which makes it a required argument of
`NotesCompanion.insert` — the same guard `titleFolded` gets, so a new
insert cannot leave a note unranked. `NoteSnapshot.rank` and `Note.rank`
become non-nullable, `toJson` writes the field unconditionally, and
`fromJson` refuses a payload without one with a `FormatException`, in the
shape `parseRecordTime` already uses for a required field. `Note` carries it
because `Note` claims to be everything about a note but its document, and
because the drop then reads its neighbours' ranks off the list it already
holds rather than round-tripping to the database mid-gesture.

The schema version stays 1 and there is no migration. A developer holding an
older database clears it — `app_database.dart:57-65` already says that is
the rule until there is an install worth migrating.

### 2. Minting, and the order the query runs in

`NoteRepository.lowestRank()` is `select min(rank) from notes` — over every
note, archived and trashed included, so a minted rank is below all of them
whichever section its note turns up in. `NoteService._mintTopRank()` is
`rankBetween(null, await lowestRank())`, called inside the transaction that
does the insert, and it is the one mint: `createNote` and
`_writeConflictCopy` both use it, and `_writeConflictCopy` overwrites the
rank the forked payload carried rather than inheriting it.

`NoteSortOrder` gains `manual('Manual')` as its **first** entry — the sheet
renders `NoteSortOrder.values` in order — and the cubit starts on it.
`_termsFor(manual)` is `rank ASC, id ASC`. The id is not decoration: minting
is deterministic, so two offline devices produce the same string for their
first note, and without a tiebreak SQLite is free to order those two
differently on each device.

### 3. Geometry: point to index, index to preview

`MasonryLayout.insertionIndexAt(Offset)` answers where a point would insert,
in `0..cardCount`:

```text
the card whose rect contains the point, else the card whose centre is
nearest it; then that index, plus one if the point is below the card's
centre on the main axis.
```

Pure, and unit-tested against the packing the same file produces.

`layout/note_reorder_drag.dart` is the session it feeds: a small immutable
value holding the note id, the index it started at, the current target, the
grab offset, and the anchor — the layout's origin in global coordinates and
the scroll offset, both captured at drag start. It answers three questions
and holds no widget:

```dart
Offset pointerInLayout(Offset globalPosition, double scrollOffset);
List<NoteListItem> previewOrder(List<NoteListItem> items);
({String? previous, String? next}) neighboursIn(List<NoteListItem> preview);
```

**The anchor is captured, not derived per frame.** The card's own render box
gives the layout origin exactly once, on the update that starts the drag,
before anything re-packs: `origin = cardGlobalTopLeft - rectOf(fromIndex)
.topLeft`. Afterwards the only thing that moves it is the scroll, and the
scroll offset is readable. That is the whole of the coordinate story — no
`RenderSliver` walking, no viewport arithmetic.

### 4. The drag itself

`NoteCard` gains two callbacks beside `onLongPress`, and decides nothing
with them — the card reports the gesture and the list says what it means,
which is the division already documented on `onLongPress`:

```dart
void Function(LongPressMoveUpdateDetails details, Rect cardGlobalRect)? onPressMove;
VoidCallback? onPressEnd;
```

Both null wherever nothing reorders, which is how the archive, a label view
and every non-manual order end up with no drag and a working long press.

`_NotesMasonry` runs it:

- **Start.** The first `onPressMove` past `kTouchSlop` opens a
  `NoteReorderDrag` from that update's `cardGlobalRect`, clears the
  selection through the cubit (the app bar goes back to normal), and puts an
  `OverlayEntry` on screen holding a `NoteCard` for the dragged item with
  `selected: true`, positioned so the grab offset keeps the card under the
  finger.
- **Move.** `insertionIndexAt(drag.pointerInLayout(...))` gives a target,
  clamped to this section — a pointer that wanders into the other section
  clamps to the nearer end, which is how "a drag stays inside its section"
  is enforced without a rule of its own. When the target changes, the
  section re-packs `previewOrder(widget.items)`'s heights into a new
  `MasonryLayout`; the dragged item's own tile builds an empty box, so the
  gap the packing opens *is* the preview. `EdgeDraggingAutoScroller`, built
  over `Scrollable.of(context)`, gets the overlay card's global rect on
  every update and its `onScrollViewScrolled` recomputes the target from the
  last known pointer position.
- **Settle.** Each card is wrapped in `widgets/settling_card.dart` —
  `SettlingCard(delta:)`, which translates its child by a delta and tweens
  it to zero whenever the delta changes. The state keeps the previous
  layout, so `delta = previousRect.topLeft - newRect.topLeft` per note; the
  sliver puts the card in its new tile and the tween carries it from where
  it was. Cards are keyed `ValueKey(noteId)` with a `findChildIndexCallback`
  on `SliverGrid.builder`, or the element is rebuilt at the new index and
  the animation has no state to run from.
- **Drop.** `neighboursIn(previewOrder(...))` gives the two ranks,
  `rankBetween` gives one string, and the cubit calls
  `NoteService.setRank`, which writes one row and queues one record through
  `_writeThenQueue` like every other note write. A drag that never started,
  or one whose target is where it began, writes nothing. The preview order
  is held until the next emission arrives, so nothing snaps back between the
  write and the stream.

`setRank` stamps `updatedAt`, as `update` and `setColour` already do for
pinning, archiving and colour. It is the same reading of the column those
made: the note record changed and the change is owed to the account.

### Shapes rejected

- **Suffixing minted ranks with the note id** to make collisions
  impossible. It makes them unlikely, not impossible — two concurrent drags
  into one slot tie whatever minting does — so the id tiebreak is needed
  either way, and the suffix would buy a lower probability for a permanent
  wrinkle in every rank.
- **A drop indicator instead of a re-flow.** In a masonry the packing after
  the drop can differ from what an outline implied, so the honest preview is
  the packing itself.
- **`ReorderableListView` / a package.** Neither reorders a masonry, and
  the geometry this needs is already a value in this repository.
- **A second recognizer for the drag** (`LongPressDraggable` beside the
  long press). Both want the pointer at the same instant and the arena
  grants it to one; `notes-list.md` records that this was already decided.

## Files to Modify

```yaml
frontend/lib/notes/data/notes_table.dart:
  why: "rank stops being nullable; its doc comment stops saying 'null until
        first reordered' and says what mints it"
frontend/lib/notes/domain/note.dart:
  why: "required String rank -- the list reads neighbours off what it holds"
frontend/lib/notes/domain/note_snapshot.dart:
  why: "required rank; always in toJson; fromJson throws FormatException
        without one"
frontend/lib/notes/data/note_repository.dart:
  why: "insert writes the rank; _toNote reads it; lowestRank() and
        setRank(); _termsFor gains manual and its id tiebreak"
frontend/lib/notes/domain/note_service.dart:
  why: "_mintTopRank(); createNote and _writeConflictCopy mint (replacing
        the 'deliberately unranked' comment); setRank funnels the drop"
frontend/lib/notes/domain/note_sort_order.dart:
  why: "manual, first in the enum so the sheet offers it first"
frontend/lib/notes/presentation/notes_list/notes_list_cubit.dart:
  why: "starts on manual; moveNote(noteId, rank) calling setRank through
        _act, so the sync badge is re-read like every other write"
frontend/lib/notes/presentation/notes_list/layout/masonry_layout.dart:
  why: "insertionIndexAt(Offset) -- the method notes-list.md reserved"
frontend/lib/notes/presentation/notes_list/layout/note_reorder_drag.dart:
  why: "NEW. the drag as a value: anchor, preview order, neighbour ranks"
frontend/lib/notes/presentation/notes_list/widgets/settling_card.dart:
  why: "NEW. translates a card by a delta and tweens it home"
frontend/lib/notes/presentation/notes_list/widgets/note_card.dart:
  why: "onPressMove and onPressEnd on the recognizer that is already there"
frontend/lib/notes/presentation/notes_list/notes_list_screen.dart:
  why: "_NotesBody says whether this view reorders; _NotesMasonry runs the
        drag, the overlay, the auto-scroller and the keys"

frontend/test/notes/note_service_test.dart:
  why: "minting at the top, a ranked conflict copy, one row per drop,
        manual ordering and its tie"
frontend/test/notes/masonry_layout_test.dart:
  why: "insertionIndexAt: containment, gaps, both halves, past the end"
frontend/test/notes/note_reorder_drag_test.dart:
  why: "NEW. preview order both directions, neighbours at either end,
        pointer mapping under a scroll delta"
frontend/test/notes/notes_list_screen_test.dart:
  why: "a drag reorders and writes one rank; no drag in the archive, a
        label view or a non-manual order; a drop at the origin writes
        nothing"
frontend/test/sync/payload_format_test.dart:
  why: "a note payload without a rank is refused -- beside the colour
        degradation cases, where noteWith() already lives"
frontend/test/**:
  why: "mechanical fallout: every Note(...) and NoteSnapshot(...) literal
        now names a rank. The compiler finds them."

doc/adr/0015-ordering-via-rank-strings.md:
  why: "the rebalance section's account of the lock; built_note now names
        the rebalance as the unbuilt part rather than the UI"
doc/architecture/records.md:
  why: "Ordering: the field is required, generation 1 means that, ties are
        possible and broken by id"
doc/architecture/scope-and-limits.md:
  why: "ordering is no longer among what is not built"
frontend/doc/architecture/scope-and-limits.md:
  why: "same, and rank_between.dart is no longer ahead of its UI"
frontend/doc/architecture/notes-list.md:
  why: "the reorder section replaces 'What this leaves for later ->
        Reordering'; the 'only half of it is used' trap is now the whole
        gesture; two new traps -- the tie a drop cannot express, and the
        captured anchor"
```

## Task Checklist

1. `notes_table.dart`, `note.dart`, `note_snapshot.dart`: rank required.
   Run `build_runner`. Expect a wall of errors; they are the checklist for
   step 2.
2. `note_repository.dart`: write the rank on insert, read it in `_toNote`,
   add `lowestRank()` and `setRank()`, add the `manual` terms.
3. `note_service.dart`: `_mintTopRank()`, wire `createNote` and
   `_writeConflictCopy`, add `setRank`. Replace the unranked-copy comment
   with why the copy is minted at the top.
4. `note_sort_order.dart` and the cubit's default. Fix the test fallout and
   get `fvm flutter test` green before touching any widget. **Everything
   above ships without a drag** — the list is orderable by rank, and every
   note has one.
5. `masonry_layout.dart`: `insertionIndexAt`, and its tests.
6. `note_reorder_drag.dart`, and its tests. Still no widget.
7. `note_card.dart`: the two callbacks, null by default.
8. `settling_card.dart`, and `_NotesMasonry` keyed with
   `findChildIndexCallback` — the re-pack and its animation, driven from a
   target index set by hand in a test before any gesture is wired.
9. `_NotesMasonry`: the drag session, the overlay, the auto-scroller, the
   drop write. `_NotesBody` passes `reorderable`.
10. Widget tests: the three "no drag here" cases first, then the reorder.
11. The docs and the ADR, in this pass.
12. `fvm dart format .`, `fvm flutter analyze`, `fvm flutter test`,
    `cairn arch check`.

## Boundaries

- **Do not touch `_withLabels`, `_withLabelsAndPreview` or `watchNote`.**
  The editor's watch must not start re-running on document writes; the two
  join builders are separate for exactly that reason and folding them is a
  per-keystroke re-measure of the whole list.
- **Do not touch `NoteCardGeometry` or `NoteCardMetrics`.** Nothing this
  task adds is a row on a card. The selection border is paint and the
  settle translation is paint; both must stay out of the prediction, and
  `note_card_metrics_test.dart`'s matrix must not need a new case.
- **Do not renumber neighbours.** One drop writes one rank, for one note.
  Anything that rewrites a second row is the rebalance, and the rebalance
  is not in this task.
- **Do not implement the rebalance**, and do not add a client-side lock.
  ADR-0015's wording is corrected and nothing else about it changes.
- **Do not bump the payload generation** and do not add a decoder for a
  rank-less payload. See the Analysis note.
- **Do not add a migration** or move `schemaVersion` off 1.
- **Do not persist the sort order.** It resets to manual on every launch
  until `F055`, which owns the settings field.
- **Do not touch the trash screen or its grid.** It keeps its fixed-extent
  layout; `watchTrash` keeps ordering by `updatedAt`.
- **Do not add a tiebreak to `lastEdited` or `dateCreated`.** They have
  none today and changing them is not this task's.
- **Do not change what a long press does when nothing reorders.** In the
  archive, in a label view and under the other three orders, a long press
  still selects and there is nothing on screen explaining why it does not
  drag.
- **Do not add a dependency.** `EdgeDraggingAutoScroller` is exported from
  `package:flutter/widgets.dart`; the packing is already here.
- **An accessible alternative to the drag is out of scope.** There is no
  keyboard or screen-reader reorder in this task and no task for one yet;
  do not invent a menu for it.

## Definition of done

```sh
cd frontend && fvm dart run build_runner build --delete-conflicting-outputs
cd frontend && fvm dart format .
cd frontend && fvm flutter analyze                 # no issues
cd frontend && fvm flutter test                    # all green
cairn arch check                                   # no new violation

# the rank is required, not defaulted: no reader substitutes for it
grep -rn "rank" frontend/lib --include=*.dart | grep -v _gen | grep "??"
#   -> returns nothing
grep -rn "nullable()" frontend/lib/notes/data/notes_table.dart | grep rank
#   -> returns nothing

# nothing outside the note funnel writes a rank
grep -rn "setRank\|rankBetween" frontend/lib --include=*.dart | grep -v _gen
#   -> rank_between.dart, note_repository.dart, note_service.dart,
#      notes_list_cubit.dart, notes_list_screen.dart and nowhere else
```

By hand, on a device (`frontend/tool/golden_path_check.py` covers the slice
but not this gesture): long-press a card, keep holding, move it — the app
bar returns to normal, the card follows the finger, the others move aside,
the list scrolls at the edges — and drop it. Re-open the app: the order
holds. Then check the same press in the archive and under "Title": it
selects and does not drag.

## Risks

```yaml
- risk: "the settle translation misbehaves inside a SliverGrid tile"
  shows_as: "cards drawn over each other during the tween, or the animation
             never running because the element was rebuilt"
  answer: "the keys and findChildIndexCallback are what make it run at all;
           check those first. The documented fallback is to ship step 8
           without the tween -- an instant re-pack still satisfies every
           acceptance criterion, and the tween can return over the same
           seam."
- risk: "the target index oscillates between two values as the re-pack
         moves the card the pointer is over"
  shows_as: "the preview flickering between two orders without the finger
             moving"
  answer: "hysteresis: keep the current target until the pointer leaves the
           rect it resolved from. Hovering the dragged card's own slot
           already resolves to its own index, which is the stable case."
- risk: "a remote emission arrives mid-drag and replaces widget.items"
  shows_as: "the preview order dropped and the cards jumping mid-gesture"
  answer: "expected and rare; the drag continues against the new items and
           the drop still writes one rank between real neighbours. Do not
           freeze the stream for the duration of a gesture."
- risk: "a drop between two notes sharing a rank lands beside them"
  shows_as: "the card one slot from where it was let go, repeatably"
  answer: "settled and accepted. It is a trap in notes-list.md, not a bug
           to work around."
- risk: "a developer's existing database has null ranks"
  shows_as: "a NOT NULL failure on open, or a crash reading a row"
  answer: "clear the app's data. Pre-v1, no migration, by decision."
```
