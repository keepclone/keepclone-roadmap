# Give the two date orders a tie-break

# Abstract

Colour five notes at once and they may swap places afterwards

# Context

`_termsFor` gives the two date orders one term each and nothing under it
(`frontend/lib/notes/data/note_repository.dart`):

| order | terms |
|---|---|
| `lastEdited` | `updated_at` |
| `dateCreated` | `created_at` |
| `title` | `title_folded = ''`, `title_folded`, `updated_at DESC`, `id ASC` |

Both date columns are stored to the second, so two notes sharing one have
nothing left to compare. SQLite is then free to return them in either
order, and free to return them differently the next time the query runs —
which is every time anything writes to the tables the stream reads
(`frontend/doc/architecture/persistence.md`). The cards swap for no reason
the user can see.

The title order had this and fixed it: `B008` added `updated_at DESC, id
ASC` under the alphabet, because every untitled note folds to the same
empty string and there ties are the normal case rather than an accident.
`F059` then left the date orders alone on the grounds that a tie there
needs two notes written inside the same second, and nobody had reported
one.

**That reasoning is weaker than it looked.** Every note write stamps
`updated_at = DateTime.now()` (`note_repository.dart`, and
`NoteService._write` above it), and the multi-select bar writes a whole
selection inside one transaction — `setPinned`, `setColourOfAll`,
`addLabelToAll`, each looping the single-note path. Colouring five
selected notes therefore lands five identical stamps, and the list is
showing "Last edited", which is its default order. A tied run of five in
the default order is reachable by an ordinary gesture, not by a
coincidence.

## What is already settled

- **The tie-break does not flip with the direction.** `F059` established
  the rule for the title order's `id ASC` and wrote it down: a
  direction reverses the one axis the order names, and a tie-break's only
  job is to be stable. Whatever is added here is literal in both
  directions.
- **This is not an index question.** No index is being claimed for
  either column; the change is ordering terms only.

## Open questions

- **What should break the tie: `id` alone, or `updated_at DESC, id ASC`?**
  For `lastEdited` the two are the same thing, since `updated_at` is the
  axis. For `dateCreated` they differ: `updated_at DESC` first would put
  the most recently edited of a same-second batch at the top of that run,
  which is arguably what a user expects and is what the title order's tail
  already does. `id` alone is stable but arbitrary. This has not been put
  to the user.

# Goal

Two notes the user cannot tell apart by date keep one order, and keep it
across refreshes.

# Acceptance Criteria

- Under `NoteSortOrder.lastEdited` and `NoteSortOrder.dateCreated`, notes
  sharing a stamp to the second come back in the same order every time the
  query is read, in both directions.
- The tie-break is literal in both directions, as the title order's is;
  reversing a date order reverses only its own column.
- Nothing else about the three orders moves: the pinned term, the untitled
  bucket and the title order's existing tail are unchanged.
- Covered by tests that seed notes sharing one stamp and read the stream
  twice, as `note_service_test.dart` already does for the untitled tail.

# Evidence

- `frontend/lib/notes/data/note_repository.dart` — `_termsFor`, one term
  each for the two date orders; and the `updated_at: Value(DateTime.now())`
  every write stamps
- `frontend/lib/notes/domain/note_service.dart` — `setPinned`,
  `setColourOfAll`, `addLabelToAll`: a selection written in one
  transaction, so its notes share a second
- `frontend/doc/architecture/notes-list.md` — "A direction reverses one
  ordering term, and the four beside it are not it", which states the rule
  a new tie-break has to follow
- `B008` — the same defect in the title order, and why it was fixed there
- `F059`'s result — recorded this as a follow-up it deliberately did not do
- User conversation, 2026-08-20: raised while reviewing `F059`, and this
  task requested
