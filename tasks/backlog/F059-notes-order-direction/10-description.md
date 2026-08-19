# Choose the direction the notes order runs in

# Abstract

Title runs A→Z and nothing offers Z→A

# Context

`NoteSortOrder` is three orders with their directions baked in — last edited
and date created descending, title ascending
(`frontend/lib/notes/domain/note_sort_order.dart`). The sort sheet is a radio
list over those three values and offers nothing else
(`notes_list_cubit.dart:122`, `widgets/sort_order_sheet.dart:29`). There is no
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

# Goal

The user can reverse the order they picked, and reversing it moves only what
the order names — not the pinned section, not the untitled tail.

# Acceptance Criteria

- The chosen direction reverses the titled run under `NoteSortOrder.title`;
  pinned notes stay first and untitled notes stay last in both directions.
- The direction is reachable from the sort sheet.
- Covered by tests: both directions over the same seeded notes, asserting the
  pinned and untitled buckets did not move.

# Open Questions

These must be closed before this can be prepared. They can each move the scope.

1. **Which orders get a direction — all three, or title only?** Oldest-edited
   first and oldest-created first are meaningful but rarely wanted, and each
   one is a second cell in whatever persists the choice.
2. **Where does the control go?** A toggle beside the selected row in the
   existing sheet, or a second group under it. The sheet is a plain
   `RadioListTile` list today and a direction is not a fourth radio.
3. **Does the direction persist, and where?** `F055` puts the order in the
   account settings record. If it lands first this extends that field
   additively; if this lands first `F055` has two things to carry. Either way
   it is one decision, not two, and `F055`'s rule holds: reading a setting must
   mint no record.
4. **Does the reversed title order read as reversed?** Descending with
   untitled still last means the list is not a pure reversal of itself. That
   was the deliberate answer in `B008`, but nobody has looked at it on screen.

# Evidence

- User instruction, 2026-08-19: file this after `B008` is planned
- `frontend/lib/notes/domain/note_sort_order.dart` — three orders, directions
  baked in, and the pinned rule this inherits
- `frontend/lib/notes/presentation/notes_list/widgets/sort_order_sheet.dart:29`
  — the radio list a direction has to fit into
- `B008`'s plan — the five ordering terms and which of them a direction means
