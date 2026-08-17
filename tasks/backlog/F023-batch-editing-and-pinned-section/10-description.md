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
would mean unpicking it one task later.

## What a batch write is has not been decided

`NoteService` has `togglePinned` and `toggleArchived`, both single-note, and
no batch anything. Ten notes pinned at once is ten note rows, ten snapshots
and ten outbox rows however it is written — a note is the unit of sync
(`doc/adr/0011-one-snapshot-per-note.md`) — but whether it is one
transaction or ten, and whether the outbox coalesces the pass, is open.
Preparation settles it.

`copy` is more open still: there is no user-facing copy operation anywhere
in the app. The fork path builds copies internally
(`note_service.dart:_writeConflictCopy`), which is the shape to reuse, not
the behaviour — a deliberate copy is not a conflict copy and must not be
titled or marked as one.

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
  archive, delete and copy.
- Tapping a card while multi-select is on toggles its selection instead of
  opening it; close, and the system back gesture, leave multi-select with
  nothing selected.
- Deselecting the last note leaves multi-select, the way Keep does.
- Pinning from that bar moves the selected notes into the pinned section
  `F052` built, without a per-card control returning.
- The bar's actions apply to every selected note, and what one press writes
  is one decision recorded in the task, not a loop discovered at review.
- Multi-select works in the archive and label views as well as the main
  list; the trash keeps its own screen and its own card and is untouched.
- Covered by widget tests: entering and leaving selection, the count, each
  action over more than one note, and that a selected card is the same
  height as an unselected one.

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
