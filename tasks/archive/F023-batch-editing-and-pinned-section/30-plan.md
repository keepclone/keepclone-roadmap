# Plan

# Analysis

## What the list is today

`notes_list_screen.dart` is one `Scaffold` whose `AppBar` holds
`NotesSearchBar` and two account buttons, over a `CustomScrollView` of one
or two `_NotesMasonry` slivers — `Pinned` and `Others` when anything is
pinned, one unnamed run when nothing is (`F052`). A card is built by
`_NotesMasonryState._buildCard`, which hands `NoteCard` the item, the label
index, an attention message and one callback, `onTap`, that pushes the
editor. There is no gesture on a card but that tap, and no notion of a
selection anywhere in the slice.

`NotesListCubit` owns everything the screen reads: the visible notes, the
view (`active` / `archived` / `label`), the label index, the column count
and the sort order. The same screen serves all three views, so multi-select
in the archive and in a label view is free once it exists on the main list.

`NoteCard` draws a `Card` → `InkWell` → `Padding` → `Column` of fixed rows,
and every number in it lives in `NoteCardGeometry`, which
`layout/note_card_metrics.dart` reads to predict the card's height before
the card exists (`doc/adr/0031-the-notes-list-computes-its-own-layout.md`).
`note_card_test.dart` asserts prediction against measurement exactly, over
twelve arrangements at two widths and three text scales.

## What `NoteService` offers

`togglePinned` and `toggleArchived` read the note, flip one field and go
through `_write` → `_writeThenQueue`, which opens a transaction, writes the
row and calls `_gateway.markDirty` only when the row changed
(`note_service.dart:163-173`, `:660-685`). `trash` and `restore` take the
same path through `_writeThenQueue`. `addLabel` / `removeLabel` open their
own transaction and `touch` the note when the link table changed.

There is no batch operation of any kind. `Transactor.run` is reentrant and
its marker lives on the zone, so a batch method can wrap the existing
per-note writes and they nest into its transaction rather than opening
their own — which is what makes `markDirty`'s in-transaction guard hold
without a second write path.

## What the label screen offers

`LabelsScreen.select(noteId:)` loads that one note's raw label ids into
`_noteLabelIds`, renders a `CheckboxListTile` per active label with
`index.carriesLabel(_noteLabelIds, label.id)` as its value, and re-reads
the note after every write. `_createOnNote` mints a label through
`LabelService.idForName` and links it. Taking a label off removes **every**
id resolving to it (`LabelIndex.idsResolvingTo`), because a note can carry
both sides of a merge.

# Implementation Strategy

## The gesture

One `LongPressGestureRecognizer` per card, and it comes from a plain
`GestureDetector`: Flutter builds exactly one recognizer for the whole
`onLongPress*` family, so a detector given `onLongPressStart` today and
`onLongPressMoveUpdate` by `F026` is the single recognizer the acceptance
criterion asks for. `RawGestureDetector` would be the same recognizer with
more ceremony, and `InkWell.onLongPress` would be the wrong one — it
reports the press and nothing after it.

It wraps the `Card` **inside `NoteCard`**, so the recognizer is one per
card by construction and `F026` finds it in the file whose gesture it is
extending. The card's existing `InkWell.onTap` keeps the tap; what a tap
does changes at the caller, not here.

Shapes rejected: a `LongPressDraggable` (the description already rules it
out — two recognizers, one arena, one winner), and selection state held in
`_NotesMasonryState` (two instances, two selections, and the app bar can
see neither).

## Where the selection lives

In `NotesListState`, as `Set<String> selectedNoteIds`, with
`bool get selecting => selectedNoteIds.isNotEmpty`. The cubit already holds
the `NoteService` every action needs and already owns the view switches
that have to clear a selection, and the app bar is a function of state
rather than of any one card. `freezed` compares collections deeply, so a
`Set` field does not break `NotesListState`'s equality.

Three rules, all in the cubit:

- `_emitVisibleNotes` prunes the selection to the ids still visible, so a
  note trashed on another device drops out of it rather than being acted
  on by the next press. Pruning to empty leaves multi-select, which is the
  same rule as deselecting the last note by hand.
- `_switchTo` clears the selection: the archive and the main list are
  different sets of notes and a selection carried across is a selection of
  notes nobody can see.
- `toggleSelected(id)` adds or removes; `clearSelection()` leaves.

## The bar

`NotesListScreen.build` chooses between the existing `AppBar` and a
`_SelectionAppBar` on `state.selecting`. The selection bar carries, in
order: a close `IconButton`, the count as the title, then pin, colour and
label as `IconButton`s, then a `PopupMenuButton` holding archive and
delete. A `PopupMenuButton` rather than the editor's bottom sheet — an app
bar's overflow is a menu everywhere else in Material, and the editor's
sheet is a bottom-bar idiom.

While selecting: the `FloatingActionButton` is hidden (Keep hides it, and
creating a note has nothing to do with a selection),
`drawerEnableOpenDragGesture` is false so the edge swipe does not fight the
long press, and a `PopScope(canPop: false)` turns the system back gesture
into `clearSelection()`.

The pin control **sets rather than toggles**: `pinned` is false when every
selected note is already pinned, true otherwise, and the icon and tooltip
follow the same test.

## The batch writes

Four methods on `NoteService`, each one `_transactor.run` around the
existing per-note path, so every row and every `markDirty` lands in one
commit:

```dart
Future<void> setPinned(Iterable<String> noteIds, {required bool pinned});
Future<void> setArchived(Iterable<String> noteIds, {required bool archived});
Future<void> trashAll(Iterable<String> noteIds);
Future<void> restoreAll(Iterable<String> noteIds);
```

Ten notes are ten records, ten snapshots and ten outbox rows whatever the
transaction shape — a note is the unit of sync
(`doc/adr/0011-one-snapshot-per-note.md`) — so the transaction buys
atomicity and nothing else, which is what it is for. `markDirty` stays
inside it because that is the rule the guard in `RecordGateway` enforces
(`doc/adr/0016-snapshot-cadence-and-retention.md`).

The single-note `togglePinned` / `toggleArchived` / `trash` / `restore`
stay exactly as they are: the editor is their caller and a toggle is the
right verb for one note with its state on screen.

## Archive, delete and their undo

Both follow the editor's `_trashNote` (`note_editor_screen.dart:328-372`):

- **Archive** writes, then shows `N notes archived` with an `Undo` that
  calls `setArchived(ids, archived: false)`. No question first — archiving
  is reversible and the notes are still in the archive view.
- **Delete** asks `confirmTrashNote`-shaped question first, naming the
  account's retention window from `SettingsService`, then `trashAll`, then
  `N notes moved to trash` with an `Undo` calling `restoreAll(ids)`. A new
  plural confirmation goes beside the singular one in
  `trash/widgets/trash_confirmations.dart`, which is the file that already
  owns "the question asked before a note leaves, wherever it is asked
  from".

The ids are captured before the first `await`, and the selection is
cleared after the write, so the undo acts on what was selected rather than
on what the list now holds.

In the archive view the more menu's first entry is **Unarchive**, calling
`setArchived(ids, archived: false)` — the same control reading the view it
is in, not a second one.

## Labels over a selection

`LabelsScreen.select` takes `List<String> noteIds` instead of one id.
`_noteLabelIds` becomes `Map<String, List<String>> _labelIdsByNote`, loaded
for every selected note and re-read after each write. A row's value is
tri-state:

```
every note carries it   -> true
some notes carry it     -> null   (tristate: true)
no note carries it      -> false
```

`CheckboxListTile(tristate: true)` renders the dash. Ticking calls
`NoteService.addLabelToAll(noteIds: …, labelId: …)`; unticking resolves
each note's ids through `LabelIndex.idsResolvingTo` and calls
`removeLabelsFromAll`, both one transaction, both touching a note once
whatever the number of links that moved. A label created from the screen
lands on every selected note by the same path.

The one-note callers (`openLabelSelection`, the editor's chips and its more
menu) pass a single-element list; the screen's title becomes
`Label note` / `Label N notes` on the count.

## Colour

The colour button opens `showNoteColourSheet` and applies what it returns
to every selected note through a batch setter shaped like the others.
**This depends on `F014`**, which is the task immediately before this one
in v1 and which owns the colour field, the palette and the sheet's return
value; `F014`'s own criteria already say its sheet is the one this bar
opens. If `F014` has not landed when this is executed, the button opens
today's placeholder sheet, which returns nothing and writes nothing — say
so and stop rather than inventing the field here.

## The selection border

`NoteCard` takes `bool selected` and, when set, gives its `Card` a `shape`
with a `BorderSide` in `colorScheme.primary`. `Material` paints a shape's
border over its child rather than padding by it, so the card's box does not
move and `NoteCardMetrics` needs no change — but that is the property the
whole layout rests on, so it is asserted rather than assumed: a test
measures a selected and an unselected card and checks the heights are
equal.

**If that assertion fails**, the fallback is a `Stack` with the border in a
`Positioned.fill(IgnorePointer(DecoratedBox(...)))` over the card's
existing child, which costs no layout at all by construction. Take that
before touching `NoteCardGeometry`: a selection border in the geometry
would make a card's predicted height depend on a transient UI state, and
the memo in `_NotesMasonryState` is keyed on content that does not include
it.

# Files to Modify

```yaml
frontend/lib/notes/domain/note_service.dart:
  why: the batch writes — setPinned, setArchived, trashAll, restoreAll,
       addLabelToAll, removeLabelsFromAll, and the colour setter F014's
       field allows. Each one transaction around the existing per-note path.

frontend/lib/notes/presentation/notes_list/notes_list_state.dart:
  why: selectedNoteIds, and the selecting/allPinned getters the bar reads.

frontend/lib/notes/presentation/notes_list/notes_list_cubit.dart:
  why: toggleSelected, clearSelection, the batch actions, pruning the
       selection in _emitVisibleNotes and clearing it in _switchTo.

frontend/lib/notes/presentation/notes_list/notes_list_screen.dart:
  why: the app bar swap, PopScope, the hidden FAB, and routing a card's tap
       to select-or-open and its long press to the cubit.

frontend/lib/notes/presentation/notes_list/widgets/note_card.dart:
  why: the GestureDetector holding the one recognizer, the selected flag and
       the border. No change to NoteCardGeometry.

frontend/lib/notes/presentation/notes_list/widgets/selection_app_bar.dart:
  why: new — close, count, pin, colour, label, and the overflow menu.

frontend/lib/notes/presentation/labels/labels_screen.dart:
  why: select mode over N notes, tri-state rows, and the batch writes behind
       them.

frontend/lib/notes/presentation/trash/widgets/trash_confirmations.dart:
  why: the plural "delete N notes?" beside the singular one.

frontend/test/notes/notes_list_screen_test.dart:
  why: entering and leaving selection, the count, the actions, the archive
       and label views.

frontend/test/notes/note_card_test.dart:
  why: a selected card is exactly as tall as an unselected one.

frontend/test/notes/note_service_test.dart:
  why: each batch write over more than one note, and the mixed-selection set.

frontend/test/notes/labels_screen_test.dart:
  why: tri-state over a selection, ticking, unticking, creating.

frontend/doc/architecture/notes-list.md:
  why: multi-select is now part of how this screen works, and the gesture
       seam F026 inherits is exactly the kind of thing that page records.
```

# Task Checklist

1. `NoteService`: `setPinned`, `setArchived`, `trashAll`, `restoreAll` —
   one transaction each, over the existing per-note writes. Tests first or
   beside; they are plain VM tests against the real service.
2. `NoteService`: `addLabelToAll`, `removeLabelsFromAll`, one transaction
   each, one `touch` per note whatever the number of links.
3. `NotesListState`: `selectedNoteIds`, `selecting`, `allSelectedPinned`.
   Run `build_runner` — it is a `freezed` class.
4. `NotesListCubit`: `toggleSelected`, `clearSelection`, the action methods,
   the prune in `_emitVisibleNotes`, the clear in `_switchTo`.
5. `NoteCard`: `selected` and `onLongPress`, the `GestureDetector`, the
   border. Add the equal-height test and keep the prediction matrix green.
6. `selection_app_bar.dart`, driven by facts and callbacks so a widget test
   can build it without a cubit.
7. `notes_list_screen.dart`: the swap, `PopScope`, the FAB, the drawer drag,
   and the tap that selects instead of opening while selecting.
8. Archive and delete: the plural confirmation, the two snackbars, the two
   undos.
9. `LabelsScreen.select` over N notes, tri-state, and the single-note
   callers passing a one-element list.
10. Colour: open the sheet, apply what it returns to the selection.
11. Widget tests over the whole list: entering, the count, leaving three
    ways, each action over two notes, the mixed pin, and the archive view.
12. Update `frontend/doc/architecture/notes-list.md`.
13. `fvm dart format .`, `fvm flutter analyze`, `fvm flutter test`,
    `cairn arch check`.

# Boundaries

- **`NoteCardGeometry` does not change, and neither does
  `layout/note_card_metrics.dart`.** A card's predicted height must stay a
  function of its content alone. Selection is a transient UI state; putting
  it into the geometry would make the memo in `_NotesMasonryState` — keyed
  on the `NoteListItem` and its labels — wrong the moment a card is
  selected, and the symptom is cards drawn on top of each other
  (`frontend/doc/architecture/notes-list.md`).
- **Do not touch `masonry_layout.dart` or `masonry_grid_delegate.dart`.**
  `F026` is what reaches into the layout model; this task adds a gesture
  above it and nothing else.
- **Do not touch the trash.** `trash_screen.dart`, `trashed_note_card.dart`
  and `trash_cubit.dart` keep their own screen, card and fixed-extent grid.
  The only edit in that folder is the plural confirmation, in
  `trash_confirmations.dart`, which is shared by the editor already.
- **Do not change the single-note `togglePinned`, `toggleArchived`,
  `trash`, `restore`, `addLabel` or `removeLabel`.** The editor calls them
  and their behaviour is settled; the batch methods sit beside them.
- **Do not touch `_writeConflictCopy`, `keepBoth`, `_release` or anything
  on the fork path.** Copy is out of this task entirely, and the conflict
  path is not the shape a duplicate would reuse.
- **No copy entry anywhere** — not in the bar, not in the overflow, not as
  a disabled row. The menu is archive and delete.
- **Do not add a per-card control back.** No pin button, no checkbox
  overlay, no icon row: the selection border and the bar are the whole of
  what a card says about being selected (`F050` removed those buttons on
  purpose).
- **Do not implement `onLongPressMoveUpdate`.** Leave the callback
  unwired, named in a comment as `F026`'s. A half-built drag is worse than
  none and would be rewritten there.
- **Do not add the colour field, the palette or the swatches.** That is
  `F014`'s, and this task only calls what it leaves behind.
- **No new package.** `GestureDetector`, `PopupMenuButton`, `PopScope` and
  `CheckboxListTile(tristate:)` are all stock.
- **No router.** Screens are reached with plain `Navigator` pushes
  (`doc/adr/0009-no-router-until-needed.md`).

# Definition of done

```sh
cd frontend && fvm dart format .
cd frontend && fvm flutter analyze                       # zero issues
cd frontend && fvm flutter test                          # all green
cd frontend && fvm dart run build_runner build --delete-conflicting-outputs
cairn arch check                                         # no new slice edge

# the copy entry never lands
grep -rn "copy" frontend/lib/notes/presentation/notes_list/   # nothing

# the geometry is untouched
git diff --stat -- frontend/lib/notes/presentation/notes_list/layout/ \
                   frontend/lib/notes/presentation/notes_list/widgets/note_card.dart
# note_card.dart may change; layout/ must show no files

# the trash is untouched but for the shared confirmation
git diff --name-only -- frontend/lib/notes/presentation/trash/
# only widgets/trash_confirmations.dart
```

The prediction matrix in `note_card_test.dart` and the ordering assertion
in `notes_list_screen_test.dart` are the two that say the list still lays
itself out correctly; both are inside `fvm flutter test` and neither may be
loosened to pass.

# Risks

```yaml
the border changes the card's height:
  shows: note_card_test.dart's prediction matrix fails, or the new
         equal-height test does; on screen, cards overlap slightly.
  answer: the Positioned.fill overlay in the strategy above. Never
          NoteCardGeometry.

the long press and the InkWell fight:
  shows: a long press opens the editor, or a tap does nothing.
  answer: they are different recognizers in one arena and long press wins
          on timeout; if the tap is being swallowed, the detector's
          behavior is the knob, not a second recognizer.

the selection outlives its notes:
  shows: an action writes to a note that is no longer in the list, or the
         count reads higher than what is on screen.
  answer: the prune in _emitVisibleNotes, and the clear in _switchTo. Both
          have tests in the checklist.

F014 has not landed:
  shows: the colour button opens a sheet with nothing in it.
  answer: stop and say so. Do not add a colour field here.

the label screen's single-note callers regress:
  shows: labelling from the editor stops ticking what the note carries.
  answer: labels_screen_test.dart already covers the one-note path; it
          must stay green unchanged but for the constructor argument.

a large selection holds the write lock:
  shows: nothing at this scale — a selection is what fits on a screen and a
         few scrolls. If it ever matters, the answer is a bounded selection,
         not a looser transaction.
```
