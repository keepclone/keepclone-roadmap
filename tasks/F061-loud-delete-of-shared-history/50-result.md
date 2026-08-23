# Result

## Commit

```text
feat(notes): say what deleting a note takes from its copies

A conflict copy's history starts at the fork: everything before it belongs
to both notes and is stored once, under the record the copy forked off.
Deleting that record destroyed versions nothing else holds, and the app
said nothing about it. ADR-0027 §4 called the dangling pointer benign,
which was true of the pointer and false of the person holding it.

Every deletion a person confirms now names how many live notes hold their
past under what is going, and can be cancelled: one note, a selection,
delete-forever, empty-trash. A note nothing forked off asks exactly the
question it always asked, word for word. The window expiring asks nobody,
so a trashed note says on its own card what still depends on it while the
clock is running.

Closes F061
```

## Summary

The warning is one count, computed one way, read by two kinds of caller.
`liveDependentsByAncestor` walks `forked_from_record_id` over a three-column
projection of `notes`: traverse every edge, trashed or not, and count only
live notes. Those are two rules, not one — a trashed note in the middle of
`B -> A -> O` still links the ends and is not itself a dependent — and
collapsing them into a single `WHERE` is the mistake the new trap is about.

The dialogs read it once through `NoteService.countHistoryDependentsOf`,
which unions the dependents over the notes being deleted and subtracts the
notes being deleted, so a copy going in the same act raises nothing. The
trash's cards read it watched, per note, because the note that ends a
dependency is somewhere else in the app entirely.

Nothing new is stored, pushed or held back: no payload field, no column, no
back-pointer on the original, no change to the automatic purge, and no
backend change at all.

One thing the plan did not anticipate: `AlertDialog` does not scroll its
content by default. It hands it whatever height is left and clips the rest
with no overflow reported, and measured on a 320x480 screen the longest of
these questions lost about two thirds of itself — at default text scale.
`_confirm` now passes `scrollable: true`, which the plan's own risk entry
had assumed was already the case.

## Changes

```yaml
frontend/lib/notes/domain/note_fork_edge.dart:      new
  One note's link to the note it forked off — id, forkedFromRecordId,
  trashed — with value equality so a watched projection can dedupe on it.

frontend/lib/notes/domain/fork_lineage.dart:        new
  liveDependentsByAncestor(edges): the walk, pure and database-free.
  Terminates on a cycle; an ancestor this device does not hold ends the
  walk and is recorded nowhere, which is the deleted_elsewhere case.

frontend/lib/notes/data/note_repository.dart:
  forkEdges() and watchForkEdges() over one selectOnly of three columns,
  ordered by id, the watch deduplicated on the edge list.

frontend/lib/notes/domain/note_service.dart:
  countHistoryDependentsOf(noteIds) and watchHistoryDependentCounts().

frontend/lib/notes/presentation/trash/widgets/trash_confirmations.dart:
  All four questions take `historyDependents` and append one paragraph
  built in one place; zero appends the empty string. `_confirm` is now
  scrollable.

frontend/lib/notes/presentation/trash/trash_state.dart:
  historyDependents: Map<String, int>, empty until the stream speaks.

frontend/lib/notes/presentation/trash/trash_cubit.dart:
  A fourth subscription, and a read the screen's two questions use.

frontend/lib/notes/presentation/trash/widgets/trashed_note_card.dart:
  The dependency line above the actions, drawn only when there is one.

frontend/lib/notes/presentation/trash/trash_screen.dart:
  The count into both questions and into each card; the menu takes the
  trashed ids rather than only their number.

frontend/lib/notes/presentation/notes_list/notes_list_cubit.dart:
  countHistoryDependentsOf, a read rather than a write.

frontend/lib/notes/presentation/notes_list/notes_list_screen.dart:
  The count into the selection's question.

frontend/lib/notes/presentation/note_editor/note_editor_screen.dart:
  The count into both of the editor's questions.

doc/adr/0027-fork-detection-and-resolution.md:
  §4's "dangles, benignly" corrected, a 2026-08-23 revision naming F061,
  and three paths added to `binds`.

frontend/doc/architecture/trash.md:
  What the four questions say, and why the two exempt paths are exempt.

frontend/doc/architecture/conflict-review.md:
  What a delete of the original costs, and the trap it leaves behind.
```

## Tests

```yaml
fvm dart format .:                nothing left to change
fvm dart run build_runner build:  clean, and its output is ignored anyway
fvm flutter analyze:              No issues found
fvm flutter test:                 1422 passed, no new skips
baseline:                         1392 at main, so 30 new claims
```

New claims, by file:

```yaml
test/notes/fork_lineage_test.dart:            the walk, 7 claims
  nothing forked off; a live copy counts; a trashed copy does not; a
  trashed copy still links its own copy; a copy of a copy; an origin this
  device does not hold; a cycle terminates.

test/notes/note_service_test.dart:            the count, 10 claims
  a reviewed copy (copy_cause cleared) still counts; a copy going in the
  same act does not; a chain through the trash; the deleted_elsewhere
  case with the record actually forgotten; the window still expires a
  note other notes depend on; the per-note map the trash reads.

test/notes/trash_screen_test.dart:            the trash, 8 claims
  delete-forever warns and cancelling writes nothing; a note nothing
  forked off asks the old question word for word; empty-trash counts the
  notes losing out rather than adding the cards up; the card says it,
  says nothing when there is nothing, and corrects itself when the last
  dependent is trashed elsewhere; the longest question can be read to
  the end on a 320x480 screen at twice the text size.

test/notes/note_editor_screen_test.dart:      both editor questions.
test/notes/notes_list_screen_test.dart:       the selection's question,
  and a copy selected with its origin not counting.
test/notes/conflict_review_screen_test.dart:  keep-one still trashes the
  copy with no dialog at all.
```

Checked by hand, not in the suite: the trashed card was measured at 1x,
1.5x, 2x and 3x text scale in a 180x220 tile and reported no overflow at
any of them — the `Expanded` preview gives way, as ADR-0031's neighbour
rule says it should. Nothing was run against a running stack; nothing in
this change touches the wire.

## Documentation

Updated:

- **ADR-0027 §4** — the dangling pointer is a cost the user is told about.
  The revision records that the correction was argued and accepted in
  `doc/design-notes/2026-08-20-one-conflict-algorithm.md` rather than
  re-arguing it, and closes that note's last open question by naming the
  two exempt paths. `binds` grew `fork_lineage.dart`, `note_fork_edge.dart`
  and `trash_confirmations.dart`.
- **`frontend/doc/architecture/trash.md`** — the four questions, the two
  exemptions, and why the screen's questions read the count instead of
  adding its cards up.
- **`frontend/doc/architecture/conflict-review.md`** — what a delete of the
  original costs, plus the trap: a trashed copy still links the chain, and
  a cleared `copy_cause` still depends on the past.

Deliberately left alone: `persistence.md`'s existing trap on drift streams
re-running, which the new watch relies on and must not restate.

## Follow-up

- **The wording promises nothing about seeing the versions.** `F028`, the
  version history browser, is still in the backlog, so what the warning
  describes is not yet visible anywhere. That is the right order — what a
  purge destroys now cannot be brought back when `F028` lands.
- **`scrollable: true` is only on this file's dialogs.** The label trash
  (`labels/labels_screen.dart`) and the account screen build their own
  `AlertDialog`s and clip the same way if their text ever grows; nothing
  there is long enough today. The fact lives in `_confirm`'s doc comment,
  where the next person editing these four will read it. If a second file
  ever hits it, it has earned a trap — and the page it would need does not
  exist yet, because this repository has no page about dialogs.
