# Batch editing on the notes list

# Abstract

Notes can only be acted on one at a time

# Context

The notes list is one flat grid with no selection of any kind
(`notes_list_screen.dart`). Acting on ten notes means opening ten notes.

Three things this task used to carry have left it, and the directory name
still remembers one of them:

- **The pinned section is now `F052`**, split out on 2026-08-15 and pulled
  into v1. `F050` takes the pin button off the card in v1, and a list that
  hides both the control and the state is worse than the one we have, so
  the section could not wait.
- **The per-card icon buttons are `F050`'s.** They are gone from the card by
  the time this task runs, so what is left here is the multi-select that
  replaces them, not their removal.
- **The wrapping title is `F050`'s too**, moved there on 2026-08-15: a
  title that wraps changes how tall a card is, and the card's height is
  what `F054` lays the list out from. It belongs with the card, not with
  the selection.

This task moved from v4 to v1 on 2026-08-15, with the rest of the notes-list
work.

## The long press is shared with `F026`, and that is a constraint

`F026` adds drag-to-reorder, and the user's interaction is one gesture:
long-press enters selection; keep holding and move, and selection ends and
the drag begins, with the dragged card keeping its border until it lands.

That cannot be built from a `LongPressDraggable` plus a long-press callback
— both want the pointer at the same instant and the gesture arena grants it
to one of them. It can be built from a single `LongPressGestureRecognizer`,
which reports `onLongPressStart` when the press is recognised and then
`onLongPressMoveUpdate` with offsets for as long as the finger stays down.

So the seam belongs here even though nothing uses its second half yet: this
task installs one recognizer per card, uses the press, and leaves the
movement callback for `F026`. Building selection on a bare `GestureDetector`
that only takes `onLongPress` would mean unpicking it one task later.

## What a batch write is, settled 2026-08-19

`NoteService` has `togglePinned` and `toggleArchived`, both single-note, and
no batch anything. Ten notes pinned at once is ten note rows, ten snapshots
and ten outbox rows however it is written — a note is the unit of sync
(`doc/adr/0011-one-snapshot-per-note.md`) — so nothing about a batch can be
coalesced on the wire, and nothing should try.

**One press is one transaction.** A batch method opens a single
`_transactor.run`, writes each row through the existing per-note path and
marks each note dirty inside it, so the selection either changes whole or
not at all. `Transactor` is reentrant, so the per-note writes nest rather
than needing a second code path
(`doc/adr/0016-snapshot-cadence-and-retention.md` is what forces the mark
to sit inside that transaction).

**The bar's actions set a value, they do not toggle one.** A selection can
be mixed, and ten `togglePinned` calls over a mixed selection invert each
note rather than doing what the user pressed. The pin control reads the
selection: it pins unless every selected note is already pinned, in which
case it unpins.

## Copy is deliberately not here

There is no user-facing copy operation in the app, and the more menu does
not add one: it carries archive and delete, and nothing else. The fork
path's `note_service.dart:_writeConflictCopy` is not the shape to reuse for
one either — a deliberate copy is not a conflict copy — and `F013` owns
what a copy is called and how two of them are compared. Duplication gets
its own task when it is wanted.

# Goal

Long-press a note to enter multi-select, act on the selection from a top
bar, and leave that bar's gesture able to become `F026`'s drag.

# Acceptance Criteria

- Long-press on a card enters multi-select and selects that card, through a
  single `LongPressGestureRecognizer` per card whose move callback is left
  free for `F026`.
- A selected card gains a selection border that **does not change its
  height** — drawn inside the card's own bounds, so `F054`'s predicted
  height stays correct.
- While multi-select is on, the app bar is replaced by: close, the
  selection count, then pin, colour, label, and a more menu carrying
  archive and delete.
- Tapping a card while multi-select is on toggles its selection instead of
  opening it; close, and the system back gesture, leave multi-select with
  nothing selected.
- Deselecting the last note leaves multi-select, the way Keep does.
- Pinning from that bar moves the selected notes into the pinned section
  `F052` built, without a per-card control returning. It **sets** rather
  than toggles: it unpins only when every selected note is already pinned.
- Every action is one transaction over the whole selection, with one dirty
  mark per note inside it.
- Archive and delete each say what they did and offer an undo, the way the
  editor's trash already does; delete asks first, naming the account's
  retention window.
- The label button opens `LabelsScreen.select` over the whole selection: a
  label every selected note carries is ticked, one some of them carry is
  indeterminate, ticking puts it on the notes missing it and unticking
  takes it off all of them. A label created there lands on all of them.
- The colour button opens the palette sheet `F014` wires and applies the
  chosen colour to every selected note.
- Multi-select works in the archive and label views as well as the main
  list; the trash keeps its own screen and its own card and is untouched.
- Covered by widget tests: entering and leaving selection, the count, each
  action over more than one note, the mixed-selection pin, and that a
  selected card is the same height as an unselected one.

# Evidence

- `frontend/lib/notes/presentation/notes_list/notes_list_screen.dart` — one
  flat grid, no long-press and no selection
- `frontend/lib/notes/domain/note_service.dart:163-173` — the two
  single-note toggles that are all there is
- `api.flutter.dev`, `LongPressGestureRecognizer` — `onLongPressStart` and
  `onLongPressMoveUpdate`, the one recognizer that gives both halves
- `F052` — the pinned section this task's pin action moves notes into
- `F050` — where the per-card icon buttons and the wrapping title are
- `F026` — the drag that escalates out of this task's long press
- `F014` — the colour and the palette sheet this bar's colour button opens
- User instruction, 2026-08-19: one transaction per press; the bar carries
  pin, colour and label, the more menu archive and delete; no copy
