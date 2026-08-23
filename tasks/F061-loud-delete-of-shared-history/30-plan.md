# Plan

## Analysis

### What holds the shared past, and what points at it

`notes.forked_from_record_id` / `forked_from_change_id`
(`frontend/lib/notes/data/notes_table.dart:73`) are written once when a copy
is minted and never cleared —
`NoteRepository.clearCopyCause` deliberately leaves them alone
(`note_repository.dart:268`). So the dependency is permanent and **outlives
the copy marking**: a copy the user has already reviewed with "keep both"
still depends on the original's versions.

That is why `NoteRepository.watchCopyMarks` (`note_repository.dart:198`)
cannot serve this task. It filters on `copy_cause IS NOT NULL`, which is
F013's *unreviewed* marking, and it joins exactly one hop.

### Where a purge can start

```yaml
confirmed by a person:
  editor          note_editor_screen.dart:379   confirmTrashNote
  editor          note_editor_screen.dart:419   confirmDeleteForever
  selection bar   notes_list_screen.dart:221    confirmTrashNotes
  trash card      trash_screen.dart:106         confirmDeleteForever
  trash menu      trash_screen.dart:75          confirmEmptyTrash
unattended:
  window expiry   NoteService.trashedPastWindow -> SyncEngine flush
not a delete on its own terms:
  keep-one        NoteService.keepTheirsOf / keepMineOf -> trash(copyId)
```

Four confirmation functions cover the five confirmed sites, and all of them
live in `trash/widgets/trash_confirmations.dart`. Every calling widget can
already reach `NoteService`: the editor reads it from context, `TrashCubit`
and `NotesListCubit` both hold one.

### The walk

`deleted_elsewhere` copies point at a record that was purged, so they never
match a row in the local `notes` table and fall out for free. A chain
`B -> A -> O` is possible, because a copy can itself be edited in two places.
A **trashed** `A` still links `B` to `O`: it must be walked through, and it
must not be counted.

There is no `customSelect` anywhere in `frontend/lib/` today. Drift's typed
API cannot express `WITH RECURSIVE`, so the closure is computed in Dart over
a narrow projection of `notes` — decided with the maintainer during
preparation, over a raw recursive CTE, because it keeps SQL strings out of
the codebase, makes the walk unit-testable without a database, and removes
the hand-declared `readsFrom` a watched `customSelect` would need.

## Implementation Strategy

One pure function, one projection, two readers.

```text
notes (id, forked_from_record_id, trashed_at)
        │  selectOnly, so this stream does not carry title or body
        ▼
List<NoteForkEdge>
        │  liveDependentsByAncestor()  — pure, no database
        ▼
Map<String, Set<String>>   ancestor id -> live notes whose past it holds
        │                                  (walked through trashed links)
        ├── dialogs:  union over the seeds, minus the seeds, .length
        └── trash:    map[trashedNoteId]?.length
```

The map is built by walking **up** from each live note through
`forkedFromRecordId`, adding that note to every ancestor it reaches. One pass,
depth is one or two in practice, and a `visited` set per walk makes a cycle
terminate rather than hang.

Excluding the seeds is what makes "trash a note together with its only copy"
raise nothing: afterwards nothing live depends on that history.

Shapes rejected on the way:

- **Raw recursive CTE** (`customSelect`) — see Analysis.
- **A stored count or a synced field.** The AC forbids new synced state, and
  ADR-0027 §4 already refuses a back-pointer on the original: pushing a
  version whose only content is bookkeeping injects an edit nobody made.
- **Holding the note back from the automatic purge.** Rejected in
  `doc/design-notes/2026-08-20-one-conflict-algorithm.md`: it needs storage
  the user can neither see nor reclaim.
- **Reusing `watchCopyMarks`.** Wrong lifetime and wrong depth — see
  Analysis.
- **A dialog on keep-one.** ADR-0027 §5 requires that flow stay free of
  modals.

## Files to Modify

```yaml
frontend/lib/notes/domain/note_fork_edge.dart:            new
  One note's link to the note it forked off, as the walk needs it:
  id, forkedFromRecordId, trashed. Value equality, so the stream can
  dedupe on it.

frontend/lib/notes/domain/fork_lineage.dart:              new
  liveDependentsByAncestor(edges) -> Map<String, Set<String>>, pure.
  Walks through trashed links, counts only live notes, terminates on a
  cycle. Says in its doc comment why a trashed link is still a link.

frontend/lib/notes/data/note_repository.dart:
  forkEdges()      one-shot, for the dialogs.
  watchForkEdges() the same projection, watched, .distinct() for the
                   reason watchCopyMarks is deduped: drift re-runs on any
                   write to `notes`, and a title edit must not wake the
                   trash. selectOnly over three columns, never the row.

frontend/lib/notes/domain/note_service.dart:
  countHistoryDependentsOf(Iterable<String> noteIds) -> Future<int>
  watchHistoryDependentCounts() -> Stream<Map<String, int>>

frontend/lib/notes/presentation/trash/widgets/trash_confirmations.dart:
  Each of the four confirm functions takes `historyDependents`; zero
  leaves the existing sentence untouched, word for word. One shared
  builder for the added paragraph, so the four cannot drift apart.

frontend/lib/notes/presentation/trash/trash_state.dart:
  historyDependents: Map<String, int>, defaulting empty.

frontend/lib/notes/presentation/trash/trash_cubit.dart:
  A fourth subscription, on watchHistoryDependentCounts().

frontend/lib/notes/presentation/trash/widgets/trashed_note_card.dart:
  The dependency line, above the actions.

frontend/lib/notes/presentation/trash/trash_screen.dart:
  Counts into confirmDeleteForever and confirmEmptyTrash; the count into
  each card.

frontend/lib/notes/presentation/notes_list/notes_list_screen.dart:
  The count into confirmTrashNotes, over the selection.

frontend/lib/notes/presentation/note_editor/note_editor_screen.dart:
  The count into confirmTrashNote and confirmDeleteForever. Read before
  the first await, the way the window already is.

doc/adr/0027-fork-detection-and-resolution.md:
  §4's "dangles, benignly" sentence corrected, a Revisions entry dated
  2026-08-23 naming F061, and trash_confirmations.dart added to binds.

frontend/doc/architecture/trash.md:
  What the four questions now say, and why expiry is exempt.

frontend/doc/architecture/conflict-review.md:
  forked_from outlives copy_cause, and what a delete of the original
  costs. Carries the trap below.
```

## The wording

Approved with the maintainer during preparation. The count is always a
numeral, matching `confirmTrashNotes` and `confirmEmptyTrash`.

```text
one note being deleted, one dependent
  This note holds the earlier versions of 1 other note that was split off
  it. Deleting it deletes those versions too. The note keeps its text; its
  history will start where it was split off.

one note being deleted, several dependents
  This note holds the earlier versions of 3 other notes that were split off
  it. Deleting it deletes those versions too. The 3 notes keep their text;
  their history will start where they were split off.

several notes being deleted
  These notes hold the earlier versions of 3 other notes that were split off
  them. Deleting them deletes those versions too. The 3 notes keep their
  text; their history will start where they were split off.

the trashed card
  1 note shares this note's history   /   3 notes share this note's history
```

The paragraph is appended to the existing message; the existing sentence and
the button labels do not change.

## Task Checklist

1. Establish the baseline: run every mechanical line in Definition of done
   and record what it says **before** the first edit.
2. `NoteForkEdge` and `liveDependentsByAncestor`, with their tests. The pure
   function first, because everything below is a reader of it.
3. `NoteRepository.forkEdges` / `watchForkEdges`.
4. `NoteService.countHistoryDependentsOf` / `watchHistoryDependentCounts`.
5. `trash_confirmations.dart`: the parameter and the shared paragraph.
6. The three screens, so all five confirmed sites pass a count.
7. `TrashState`, `TrashCubit`, `TrashedNoteCard`: the marker for the
   unattended path. `fvm dart run build_runner build` after the state change.
8. ADR-0027 §4 and its Revisions entry; the `binds` addition.
9. `frontend/doc/architecture/trash.md` and `conflict-review.md`, including
   the trap.
10. Run the full Definition of done and compare against step 1's baseline.

## What has to be proven

Claims, not recipes. How to isolate each is the executor's to design.

```yaml
the walk:
  - a note nothing forked off has no dependents
  - a live copy counts as a dependent of the note it forked off
  - a trashed copy does not count as a dependent
  - a trashed copy still links its own live copy to the original
  - a copy whose copy_cause was cleared by keep-both still counts
  - a deleted_elsewhere copy, whose origin is not on the device, counts
    for nothing and raises nothing
  - a cycle in forked_from terminates rather than hanging
  - a dependent that is one of the notes being deleted does not count

the dialogs:
  - each of the five confirmed sites warns when there is a dependent
  - each of them is unchanged, word for word, when there is none
  - cancelling writes nothing: no trash stamp, no purge request
  - the empty-trash count is over the whole trash, the selection count
    over the selection

the trash card:
  - a trashed note live notes depend on says so, with the count
  - a trashed note nothing depends on says nothing
  - the line corrects itself when the last dependent is trashed elsewhere,
    without the screen being rebuilt by hand

what did not change:
  - the automatic purge still drops a note whose window elapsed, whatever
    depends on it
  - keep-one still trashes the copy without a dialog
```

## Boundaries

- **`watchCopyMarks`, `NoteCopyMark`, `NoteCopyCause` and `copy_cause` are
  not touched.** They are F013's unreviewed-copy marking, with a different
  lifetime: keep-both clears the cause, and this task's dependency has to
  survive that. Reading marks here would silently stop warning about a copy
  the user reviewed.
- **`forked_from` is never written, cleared or migrated.**
  `_writeConflictCopy`, `keepBoth`, `keepBothOf`, `keepMineOf` and
  `keepTheirsOf` stay exactly as they are.
- **Nothing on the wire moves.** No new payload field, no change to
  `NoteSnapshot`, `NoteRecordHandler.payloadFields`, `notes_table` columns or
  `schemaVersion`. No payload format generation is bumped
  ([ADR-0026](../../../doc/adr/0026-payload-format-versioning.md)) — running
  `build_runner` for the freezed state is a different thing and is expected.
  No backend change at all.
- **The automatic purge stays unconditional.** `trashedPastWindow`,
  `_trashedUnder`, `purgeRequests`, `_requestPurge` and
  `SyncEngine._purgeFinishedRecords` keep their current behaviour. Skipping a
  depended-on note there is the rejected "storage the user cannot reclaim".
- **Keep-one gets no dialog.** `keepTheirsOf` / `keepMineOf` trash the copy
  silently, because ADR-0027 §5 requires that flow to stay free of modals and
  the copy is still in the trash, where the card says what depends on it.
- **The label trash is not touched** — `labels/labels_screen.dart` asks its
  own purge question, and a label record has no fork lineage.
- **No raw SQL.** `customSelect` / `customStatement` stay absent from
  `frontend/lib/`.
- **`NoteCard`'s single marker slot is not touched.** The new line is the
  trash card's, and `NoteCardGeometry`'s height prediction must not learn
  about it (ADR-0031).
- **The trash grid keeps its fixed 220-pixel tile.** The new line fits inside
  it; a masonry for the trash is after `F054`.
- **No card counts down.** `frontend/doc/architecture/trash.md` rules out a
  per-note deadline, and this line is not one: it states a dependency that is
  true until something changes it, with no time in it and nothing to
  re-render on a timer.

## Definition of done

Baseline every mechanical line before the first edit — the point is what
this change moves, not what the tree says today.

```sh
cd frontend && fvm dart format .
cd frontend && fvm dart run build_runner build
cd frontend && fvm flutter analyze          # No issues found
cd frontend && fvm flutter test             # all green, no new skips

# the walk exists, and nothing else grew a copy of it
grep -rn "liveDependentsByAncestor" frontend/lib/ | grep -v /_gen/
grep -rln "NoteForkEdge" frontend/lib/notes/domain frontend/lib/notes/data

# all four questions take the count; none of them counts on its own
grep -c "required int historyDependents" \
  frontend/lib/notes/presentation/trash/widgets/trash_confirmations.dart
                                                                 # 4
grep -rn "forkedFromRecordId" frontend/lib/notes/presentation/   # nothing

# no raw SQL was introduced
grep -rn "customSelect\|customStatement" frontend/lib/           # nothing

# F013's marking was not reused for this
grep -rn "watchCopyMarks\|copyCause" \
  frontend/lib/notes/presentation/trash/                         # nothing

# the wire did not move  (:/ is a pathspec from the repo root, so these
# read the same from frontend/ as from anywhere else)
git diff HEAD -- :/frontend/lib/notes/domain/note_snapshot.dart \
  :/frontend/lib/notes/domain/note_record_handler.dart \
  :/frontend/lib/notes/data/notes_table.dart                     # empty
git diff HEAD -- :/backend                                       # empty

# the automatic purge was not made conditional
git diff HEAD -- :/frontend/lib/sync                             # empty
git diff HEAD -- :/frontend/lib/notes/domain/note_service.dart \
  | grep -E "trashedPastWindow|_trashedUnder|purgeRequests|_requestPurge"
                                                                 # nothing

# the ADR was corrected rather than only appended to
grep -n "dangles, benignly" \
  "$(git rev-parse --show-toplevel)/doc/adr/0027-fork-detection-and-resolution.md"
                                                                 # nothing
cairn adr for \
  frontend/lib/notes/presentation/trash/widgets/trash_confirmations.dart
                                                                 # ADR-0027
cairn adr check
cairn arch check
```

## Risks

```yaml
- risk: watchForkEdges wakes the trash on every note write.
  shows_as: the trash screen rebuilding while a note is typed elsewhere.
  guard: selectOnly over three columns and .distinct() on the edge list,
         the way watchCopyMarks is deduped for the same reason. This is a
         trap already written down -- "A drift stream re-runs on any write
         to the tables it reads", frontend/doc/architecture/persistence.md,
         which cairn context already hands to whoever opens
         note_repository.dart. Do not write it a second time.

- risk: the walk counts a trashed link, or refuses to walk through one.
  shows_as: a warning that never fires on a chain, or one that fires for a
            note already in the trash.
  guard: it is two separate rules -- traverse everything, count only
         trashed_at IS NULL -- and the claim list names both.

- risk: the added paragraph pushes a confirmation dialog off a small
         screen.
  shows_as: an overflow, or a Delete button the user cannot reach.
  guard: AlertDialog scrolls its content; check the longest sentence at
         the largest text scale the app supports.

- risk: the trash card's new line overflows the fixed 220-pixel tile.
  shows_as: a RenderFlex overflow in the trash grid.
  guard: the tile is fixed by ADR-0031's neighbour rule and the preview is
         the Expanded child that gives way.

- risk: the ADR edit is made without the maintainer.
  shows_as: nothing, which is the problem.
  note:  ADR-0027 carries a preference claim (r5, owner: user), so
         doc/adr/00-RULES.md would ordinarily escalate. It does not need
         escalating again: the correction was argued and accepted in
         doc/design-notes/2026-08-20-one-conflict-algorithm.md, whose
         outcome names this task as the one that owes it. Record that
         sentence in the revision; do not re-argue the decision.

- risk: F028 (the version history browser) is still in the backlog, so the
         versions this warns about are not yet visible anywhere.
  note:  ship anyway, and do not let the wording promise a browser. What
         a purge destroys now cannot be brought back when F028 lands, so
         the warning is worth more before that screen exists than after.
```

## The trap this leaves behind

To be written into `frontend/doc/architecture/conflict-review.md`, whose
subject `forked_from` already is:

```yaml
trap:
  binds:
    - frontend/lib/notes/data/note_repository.dart
    - frontend/lib/notes/domain/fork_lineage.dart
    - frontend/lib/notes/presentation/trash/**
```

Heading, as a claim: **A trashed copy still links the chain, and a cleared
`copy_cause` still depends on the past.** The two mistakes it prevents are
filtering `trashed_at IS NULL` inside the walk instead of at the count, and
reaching for `watchCopyMarks` because it is the query that already exists.

It is one trap, not two pages: the re-running-stream fact is already a trap
in `persistence.md` and this one must not restate it.
