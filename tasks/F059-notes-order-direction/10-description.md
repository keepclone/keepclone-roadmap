# Choose the direction the notes order runs in

# Abstract

Title runs A→Z and nothing offers Z→A

# Context

`NoteSortOrder` is three orders with their directions baked in — last edited
and date created descending, title ascending
(`frontend/lib/notes/domain/note_sort_order.dart`). The sort sheet is a radio
list over those three values and offers nothing else
(`notes_list_cubit.dart:205`, `widgets/sort_order_sheet.dart:29`). There is no
way to reverse any of them.

Raised by the user on 2026-08-19 while `B008` was being prepared. Google Keep
has no direction control either, so this is beyond the reference rather than a
gap against it.

## What `B008` already settled

`B008` gives the title order five terms, and the direction question was worked
through with the user there. The answer is recorded so this task does not have
to rediscover it: **a direction flips exactly one of the five.**

| term | flips | why |
|---|---|---|
| `pinned DESC` | no | `note_sort_order.dart` states the rule: pinning exists to override the ordering, not to participate in it |
| `title_folded = '' ASC` | no | a bucketing rule, not a place in the alphabet — an untitled note has no title to show Z→A, so flipping it would make "reverse the titles" hand back a screen of notes that have none |
| `title_folded ASC` | **yes** | this is the alphabet, and the only thing a direction means |
| `updated_at DESC, id ASC` | no | tie-breaks, and the residual order of a bucket the user is not sorting |

`B008` builds the terms as a list per order (`_termsFor`), which is the shape
that makes this a one-line change in the repository. Nothing else was added
there for this task's benefit.

## What this preparation settled

Decided with the user on 2026-08-19; the plan carries the shapes.

- **All three orders get a direction**, not title alone. A control that
  appears on one row and not the others reads as a bug. `F026`'s manual
  order is the exception and is excluded: reversing an order the user
  dragged by hand has nothing to mean.
- **The control is an arrow on the selected row.** The sheet stays a radio
  list and stays one tap: another row picks that order at its natural
  direction, the selected row flips.
- **Picking a different order resets the direction** to that order's
  natural one. A reversal carried across would make "Date created" quietly
  mean oldest first.
- **The direction is not persisted.** It lives in `NotesListState` for the
  session, exactly as the order does today. `F055` persists the order and
  will have to carry the direction with it; that is `F055`'s scope, not
  this one's, and this task neither touches the settings record nor the
  payload.
- **Untitled notes stay last in both directions**, confirming `B008`.

# Goal

The user can reverse the order they picked, and reversing it moves only what
the order names — not the pinned section, not the untitled tail.

# Acceptance Criteria

- Each of the three orders runs in either direction, and the direction
  changes only the axis that order names: `updated_at` for last edited,
  `created_at` for date created, `title_folded` for title.
- Under `NoteSortOrder.title` the chosen direction reverses the titled run;
  pinned notes stay first and untitled notes stay last in both directions,
  in the same newest-first order within their tail.
- The direction is reachable from the sort sheet: the selected row carries
  an arrow showing which way it runs, and tapping that row or its arrow
  closes the sheet with the direction flipped. Tapping any other row picks
  that order at its natural direction — title A→Z, both dates newest first.
- Nothing about the settings record, the settings payload or its format
  generation changes.
- Covered by tests: both directions of all three orders over the same
  seeded notes, asserting for title that the pinned and untitled buckets did
  not move; and a widget test that the sheet hands back the flipped
  direction for the selected row and the natural one for another.

# Evidence

- User instruction, 2026-08-19: file this after `B008` is planned
- User decisions, 2026-08-19: all three orders, the arrow on the selected
  row, no persistence, untitled last
- `frontend/lib/notes/domain/note_sort_order.dart` — three orders, directions
  baked in, and the pinned rule this inherits
- `frontend/lib/notes/presentation/notes_list/widgets/sort_order_sheet.dart:29`
  — the radio list a direction has to fit into
- `B008`'s plan — the five ordering terms and which of them a direction means
- `F055` — where the direction would be persisted, once it is
