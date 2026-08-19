# Result

## Commit

```
feat(notes): act on several notes at once, from a bar of their own

A long press enters multi-select and a tap adds or removes a note; the
app bar becomes close, the count, pin, colour, label and an overflow
carrying archive and delete. Acting on ten notes meant opening ten.

Every action is one transaction over the whole selection, so it lands
whole or not at all -- a note is still one record and one version on the
wire, which is what the transaction leaves alone. The bar's controls set
a value rather than toggling one: ten toggles over a mixed selection
invert each note instead of doing what was pressed.

The long press comes from a single LongPressGestureRecognizer per card,
whose movement callback is left free: F026's drag escalates out of this
same gesture, and two recognizers would fight over the pointer. The
selection border is drawn inside the card's own bounds, so a selected
card is exactly as tall as an unselected one and the list's layout
prediction never hears about it.

Closes F023
```

## Summary

The notes list can now be acted on in bulk. A long press selects a card and
puts the list into multi-select; while it is on, a tap toggles a note instead
of opening it, the button that makes notes is hidden, the drawer's edge swipe
is off, and the system back gesture leaves the selection rather than the
screen.

Three places carry the change, and a reviewer looking for the load-bearing
parts wants these:

- **`note_service.dart`** — seven batch writes, each one transaction around
  the existing per-note path. The single-note methods are untouched.
- **`notes_list_state.dart` / `notes_list_cubit.dart`** — the selection as a
  set of ids, the getters the bar reads off it, and the prune that keeps it
  to what is visible.
- **`note_card.dart`** — one `GestureDetector` per card, and a border that
  costs no layout. This is the file `F026` extends.

## Changes

```yaml
frontend/lib/notes/domain/note_service.dart:
  setPinned, setArchived, setColourOfAll, trashAll, restoreAll,
  addLabelToAll, removeLabelsFromAll -- each `_overEach`, which is one
  `_transactor.run` around the existing per-note writes. Transactor is
  reentrant, so every markDirty still lands inside the transaction that
  wrote its row.

frontend/lib/notes/presentation/notes_list/notes_list_state.dart:
  selectedNoteIds, and the getters over it -- selecting, selectedNotes,
  allSelectedPinned (what makes pin an unpin) and sharedColour (what the
  palette opens ticked on).

frontend/lib/notes/presentation/notes_list/notes_list_cubit.dart:
  toggleSelected, clearSelection, and one method per batch action, each
  followed by a fresh reading of what sync is owed. The selection is
  pruned to the visible ids on every emission and cleared on a view
  switch.

frontend/lib/notes/presentation/notes_list/widgets/selection_app_bar.dart:
  new. Close, the count, pin, colour, label, and a PopupMenuButton
  carrying archive and delete. Facts and callbacks, no cubit.

frontend/lib/notes/presentation/notes_list/widgets/note_card.dart:
  the GestureDetector holding the one recognizer (onLongPressStart used,
  onLongPressMoveUpdate left for F026), the `selected` flag, the border
  in the card's shape, and Semantics(selected:). NoteCardGeometry is
  unchanged.

frontend/lib/notes/presentation/notes_list/notes_list_screen.dart:
  the app-bar swap, PopScope, the hidden FAB, the disabled drawer drag,
  the tap that selects instead of opening, and the archive and delete
  flows with their questions, notices and undos. The ordinary app bar
  moved into a private _ListAppBar so the swap reads as one line.

frontend/lib/notes/presentation/labels/labels_screen.dart:
  LabelsScreen.select takes noteIds. Rows are tri-state over the
  selection -- ticked when every note carries the label, a dash when only
  some do -- and a press means "on unless they all have it already". The
  editor's two callers pass a one-element list through
  openLabelSelection.

frontend/lib/notes/presentation/trash/widgets/trash_confirmations.dart:
  confirmTrashNotes, beside the singular question it delegates to for a
  selection of one.

frontend/doc/architecture/notes-list.md:
  multi-select, the one-recognizer seam F026 inherits, why the border is
  paint and not layout, and what a batch write is. Three sentences
  elsewhere that said a card's pin state is only the editor's business
  were corrected.
```

## Tests

```yaml
fvm flutter analyze: clean
fvm flutter test:    1250 passed, 0 failed (1204 before this task)
cairn arch check:    no findings
fvm dart format .:   applied
build_runner:        run; freezed picked up the new state field
```

New coverage, by file:

- **`note_service_test.dart`** — 13 cases over the batches: each write over
  more than one note, the mixed-selection set, one version queued per note,
  a note carrying none of the ids left unqueued, both sides of a merge taken
  off, and the one that matters most — a batch whose second note cannot be
  queued leaves the first unedited.
- **`notes_list_screen_test.dart`** — 22 cases: entering, the count, leaving
  three ways, the tap's two meanings, pin over two notes and over a mixed
  selection, unpin, colour, label, archive and its undo, delete with its
  question and its undo, the singular question for one note, the archive
  view's Unarchive, selecting in a label view, a note trashed elsewhere
  dropping out of the selection, the drawer being out of reach, and the
  overflow holding two entries and no copy.
- **`note_card_test.dart`** — the equal-height assertion, a selected card in
  its predicted box, the semantics flag, and the two gestures.
- **`labels_screen_test.dart`** — 7 cases over a selection: the count in the
  title, every / some / none, ticking, unticking, both sides of a merge, and
  a label created there landing on all of them.
- **`notes_list_state_test.dart`** — 7 cases over the getters the bar reads.

Not run: `tool/golden_path_check.py` (needs a device and a server, and the
golden path does not touch multi-select) and the backend suite (untouched).
Nothing was checked by hand.

## Documentation

- `frontend/doc/architecture/notes-list.md` gained a multi-select section
  with two `trap:` blocks — the one recognizer per card, and the border being
  paint rather than layout — plus what a batch write is and why it buys only
  atomicity.
- Corrected where the change made a page false: the sections paragraph now
  says the pin controls are the editor's *and* the selection bar's; the
  reordering note says the recognizer the drag escalates out of already
  exists; `note_card.dart`'s class doc no longer says pinned notes are
  legible only through the list's order; `note_colour_sheet.dart` no longer
  calls the selection bar a later thing; and `test_harness.dart` no longer
  claims nothing in `lib/` intercepts a pop.
- No ADR. Nothing was settled here that outlives the task: the batch shape
  follows ADR-0011 and ADR-0016 rather than adding to them.

## Follow-up

- **The count is nearly invisible while labelling.** `LabelsScreen`'s app bar
  becomes a filter field whenever the account has any label, so "Label 3
  notes" only shows for an account with none. Worth a task if the selection's
  size should be legible there.
- **`F026` inherits a wired recognizer.** `onLongPressMoveUpdate` on the
  card's detector is the whole of what it needs to add; nothing about the
  selection has to be unpicked first.
- **`B012` still applies to the new bar.** Its controls carry tooltips, and
  the count carries a semantics label, but the icon-only accessibility sweep
  is that task's.
