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
  field that a reader quietly substitutes for is not a required field.
- Under manual order, `watchNotes` orders by `pinned` first — as it already
  does — and then by rank.
- Dragging is offered **only on the main notes list, only under manual
  order, and only within the section the dragged note is already in**. The
  archive, a label view and the trash do not reorder; neither does any
  other sort order. Nothing explains this on screen: the drag simply is not
  there, and a long press still selects.
- A drop writes exactly one rank, through `NoteService`, for the note that
  moved — never a renumbering pass over its neighbours.
- While a card is dragged, the others move aside to show where it would
  land, and the list auto-scrolls at its top and bottom edges.
- Releasing a drag that never reached a valid position puts the card back
  where it started, with nothing written.
- ADR-0015's rebalance procedure is revisited in the same pass: it claims
  the client holds the account's advisory lock while purging superseded
  sequences, and `POST /sync/snapshots:purge` takes no such lock.
- Covered by tests: rank ordering in the query; a drop writing one rank
  between its new neighbours; no drag offered in the archive, a label view,
  or under a non-manual order; `rankBetween` at the first and last
  positions.

# Settled on 2026-08-15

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

# Open, for preparation to settle

- **How a drag position becomes an insertion index.** In a masonry the
  visual order is column packing, not rows, so "between these two cards" is
  a judgement made against `F054`'s geometry — nearest card centre and a
  side, most likely, but it has to be chosen and tested rather than
  assumed.
- **Whether the rebalance ADR-0015 describes is worth building yet.** The
  task revisits its correctness; whether anything implements it is a
  separate answer.

# Evidence

- ADR-0015:25-38 — the rank decision, and the rebalance procedure that
  names a lock the purge endpoint does not take
- `frontend/lib/core/util/rank_between.dart` — built, tested, and called by
  nothing
- `frontend/lib/notes/data/notes_table.dart` — the nullable `rank` column
- `frontend/lib/notes/domain/note_snapshot.dart:85` — `if (rank != null)`,
  the field that never travels because it is never set
- `frontend/lib/notes/data/note_repository.dart:30-33` — the ordering this
  extends
- `api.flutter.dev`, `EdgeDraggingAutoScroller` — the edge auto-scroll
  `ReorderableListView` uses, available without a dependency
- `F054` — the geometry a drop target is computed against
- `F023` — the long press this escalates
