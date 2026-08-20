# Manual note ordering

# Abstract

The rank machinery has no writer

# Context

`notes.rank`, `rankBetween` and the payload's `rank` field are all built
and nothing writes any of them, so ADR-0015 is implemented from the bottom
up with the top missing. The list offers three sort orders — last edited,
date created, title — and none of them is the user's own.

This task moved from v4 to v1 on 2026-08-15 with the rest of the notes-list
work, and gained two dependencies it did not have: `F054`, whose layout
model is what a drag asks where a card would land, and `F023`, whose long
press is the gesture this one escalates.

## The interaction, as the user described it

One gesture, two outcomes. A long press enters multi-select and selects the
card (`F023`). Keep holding and start moving, and multi-select ends — the
app bar goes back to normal — while the pressed card keeps its selection
border and follows the finger until it is dropped. The other cards move
aside to show where it would land, and the list scrolls when the drag
reaches its top or bottom edge.

`F023` installs the single `LongPressGestureRecognizer` that makes this
possible; this task uses its `onLongPressMoveUpdate`.

# Goal

A note can be dragged into the order the user wants, that order is written
as a rank through the note funnel, and it is the order the list uses by
default.

# Acceptance Criteria

- `NoteSortOrder` gains a manual entry, it is what the sort sheet offers
  first, and it is the default the app starts on.
- **Every note has a rank.** It is minted when the note is created,
  non-nullable on the row, non-nullable in `NoteSnapshot`, and always
  written to the payload. `rankBetween` already refuses a bound it cannot
  insert against, so the invariant has a guard at the one place it matters.
- **Nothing handles a payload without a rank**, because none can exist:
  this is pre-v1, there is no production data, and the schema changes in
  place with no version bump and no migration
  (`app_database.dart:57-65`). A developer holding an old database clears
  it. No `??`, no derived fallback, no compatibility rung — a required
  field that a reader quietly substitutes for is not a required field. A
  payload that arrives without one is quarantined like any other record
  this build cannot read (ADR-0024).
- Under manual order, `watchNotes` orders by `pinned` first — as it already
  does — then by rank, then by id. **Two notes can share a rank**: two
  offline devices minting their first note compute the same string, and the
  id is what makes the order identical on every device rather than left to
  SQLite.
- Dragging is offered **only on the main notes list, only under manual
  order, and only within the section the dragged note is already in**. The
  archive, a label view and the trash do not reorder; neither does any
  other sort order. Nothing explains this on screen: the drag simply is not
  there, and a long press still selects.
- A drop writes exactly one rank, through `NoteService`, for the note that
  moved — never a renumbering pass over its neighbours.
- While a card is dragged, the others move aside to show where it would
  land — animated, so a re-flow reads as intentional rather than as a jump
  — and the list auto-scrolls at its top and bottom edges.
- Releasing a drag that never reached a valid position, or that ends where
  it started, puts the card back with nothing written.
- ADR-0015's rebalance section says what actually holds: the procedure is a
  sequence of ordinary requests, each serialized on the account's advisory
  lock *server-side*, and no lock spans the push-then-purge.
- Covered by tests: rank ordering in the query, ties included; a drop
  writing one rank between its new neighbours, and at either end of a
  section; no drag offered in the archive, a label view, or under a
  non-manual order; a payload without a rank refused.

# Settled

Answered by the user on 2026-08-15:

- **Every note carries a rank**, rather than the column staying nullable
  and the query interleaving ranked and unranked notes — which SQL cannot
  do honestly, and which would make a drag between a ranked and an unranked
  neighbour undefined. The field is required outright rather than optional
  with a fallback, and the schema changes without a version bump, because
  the whole project is still pre-v1 and no data exists to be compatible
  with.
- **Manual is the default order** when nobody has chosen one. `F055`
  persists the choice; the default itself is this task's.
- **A drag stays inside its section.** The only valid drop targets are the
  positions in the section the note is already in, so a drag never pins or
  unpins. Pinning stays `F023`'s batch action and the editor's.
- **No reordering outside the main list.** Keep offers none in a label
  view, the archive or the trash, and those views have no order control
  either — so the cheapest option and the familiar one agree.

Answered by the user on 2026-08-20, in preparation:

- **A drop target is geometry, and the preview is a re-pack.** The pointer
  resolves to an insertion index on `MasonryLayout`; the section then packs
  its heights with the dragged card at that index, and each card is
  translated from where it was to where it now is and tweened home. Both
  halves are `F054`'s model doing what it was built for.
- **Ties are accepted, and broken by id.** Minting is deterministic, so two
  offline devices produce the same string for their first note; a suffix
  that made that unlikely would not make it impossible, since two
  concurrent drags into one slot tie whatever minting does. What follows is
  one honest limitation: a drop *between* two identically ranked notes
  cannot be expressed and lands beside the pair. It is written down where
  the next reader will look for it rather than worked around.
- **Everything this device creates is minted at the top** — a new note, a
  conflict copy, and a copy restored after a deletion elsewhere. One rule
  covers all three; `resolveDeleted` has no original left to sit beside, so
  no other rule could.
- **The rebalance is corrected, not built.** `POST /sync/snapshots:purge`
  does take the account's advisory lock — `SyncService.purgeSnapshots`
  calls `lockAccount` — but it is `pg_advisory_xact_lock`, scoped to that
  one request's transaction. No client holds it across a rebalance and none
  can. The ADR's wording changes; nothing is implemented and nothing is
  filed.

# Evidence

- ADR-0015:25-38 — the rank decision, and the rebalance procedure whose
  account of the lock is what this task corrects
- `frontend/lib/core/util/rank_between.dart` — built, tested, and called by
  nothing
- `frontend/lib/notes/data/notes_table.dart` — the nullable `rank` column
- `frontend/lib/notes/domain/note_snapshot.dart:85` — `if (rank != null)`,
  the field that never travels because it is never set
- `frontend/lib/notes/domain/note_service.dart:628-630` — the conflict copy
  left "deliberately unranked", which this task reverses
- `frontend/lib/notes/data/note_repository.dart:30-33` — the ordering this
  extends
- `backend/.../sync/SyncService.kt:244-252` — the purge endpoint, and the
  lock it does take
- `api.flutter.dev`, `EdgeDraggingAutoScroller` — the edge auto-scroll
  `ReorderableListView` uses, exported from `package:flutter/widgets.dart`
  and available without a dependency
- `F054` — the geometry a drop target is computed against
- `F023` — the long press this escalates
