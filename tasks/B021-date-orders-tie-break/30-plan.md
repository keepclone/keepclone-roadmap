# Plan

## Analysis

### What the code does today

`watchNotes` builds one `ORDER BY`: the shared pinned term, then
`_termsFor(order, direction)`
(`frontend/lib/notes/data/note_repository.dart:41-54`, `:496-522`).

```yaml
pinned DESC:  always, in every order and every direction
manual:       rank ASC, id ASC
lastEdited:   updated_at <axis>              # <- nothing under it
dateCreated:  created_at <axis>              # <- nothing under it
title:        title_folded = '' ASC, title_folded <axis>,
              updated_at DESC, id ASC
```

`watchTrash` (`:70-77`) is a second query with its own literal order:
`updated_at DESC`, and nothing under it.

`<axis>` is the one term the direction reaches, from `_termsFor`'s
`direction` switch. Everything else is literal — the rule `F059` recorded
in the trap "A direction reverses one ordering term, and the four beside
it are not it" (`frontend/doc/architecture/notes-list.md:260-296`).

### Why the two date orders tie

`updated_at` and `created_at` are stored to the second. Every write stamps
`updated_at = DateTime.now()` — `setRank:265`, `update:295`,
`setColour:317`, `trash:330`, `restore:352` — and `NoteService`'s batch
operations loop the single-note path inside one transaction:
`setPinned:254`, `setColourOfAll:264`, `trashAll:268`, `addLabelToAll:359`.
Five selected notes coloured at once land five identical stamps. With no
term under the axis SQLite may return that run in any order, and a drift
stream re-runs on any write to the tables it reads
(`frontend/doc/architecture/persistence.md`), so "any order" is re-decided
on every emission.

`created_at` ties are rarer — notes created inside one second — but the
column has the same resolution and the same missing term.

### What already proves the shape works

`B008` gave the title order `updated_at DESC, id ASC` and
`note_service_test.dart:496-514` is its regression test: two notes seeded
in reverse with one stamp, read **twice**, asserted by position. That test
is the template for the three this task adds.

## Implementation Strategy

Add `OrderingTerm.asc(t.id)` as the closing term of `lastEdited`,
`dateCreated` and `watchTrash`. Literal, never reached by the direction.
Three lines of ordering, three tests, two doc edits.

```yaml
lastEdited:   updated_at <axis>, id ASC
dateCreated:  created_at <axis>, id ASC
watchTrash:   updated_at DESC,   id ASC
```

**Rejected: the title order's `updated_at DESC, id ASC` tail on
`dateCreated`.** It reads well — most recently edited first inside a
same-second creation run, mirroring the untitled bucket — and it is wrong
here. Editing one note of the run would move it to the top of that run,
under the one order a user picks *because* editing leaves it alone. In
the untitled bucket the alphabet genuinely has nothing to say; here the
tie is an accident of column resolution and the fix should add no second
axis. Decided with the user, 2026-08-20.

**Rejected: copying the tail literally to both date orders.** Under a
reversed `lastEdited` that reads `ORDER BY updated_at ASC, updated_at
DESC, id ASC` — harmless, and a line every later reader has to stop and
prove harmless.

**Rejected: a second-resolution fix.** Storing a finer stamp, or an
index on either column, is a schema change for a defect that a stable
ordering term closes. The task says so and nothing here reopens it.

## Files to Modify

| File | Why it changes |
|---|---|
| `frontend/lib/notes/data/note_repository.dart` | the three ordering terms, and the two doc comments that count the terms |
| `frontend/doc/architecture/notes-list.md` | the trap enumerates the terms a direction does not reach; `id ASC` is now in every order |
| `frontend/test/notes/note_service_test.dart` | three tie tests, in the shape `:496-514` already uses |

Nothing else. No table, no companion, no generated file — this changes
which columns a `SELECT` sorts by and nothing about what is stored.

## Task Checklist

1. `_termsFor`: add `(t) => OrderingTerm.asc(t.id)` to the `lastEdited`
   and `dateCreated` arms.
2. `watchTrash`: add the same as a second element of its `orderBy` list.
3. `_termsFor`'s doc comment — the paragraph beginning "**[direction]
   reaches exactly one term per order**" says "The other three look every
   bit as flippable and are not". Make it true of the four orders as they
   now are: every order closes on a literal `id ASC`, and the direction
   still reaches only the named axis.
4. `watchTrash`'s doc comment: one clause saying why the `id` is there —
   a batch delete stamps one second across the selection.
5. `notes-list.md`, the trap at `:260`: the heading counts ("the four
   beside it"), and the bullet under `id ASC` says `updated_at` is stored
   to the second. Rename the heading so the count is not part of the
   claim — "…and the ones beside it are not it" — and say that every
   order now ends on `id ASC`. The anchor is derived from the heading
   and stored nowhere; `grep -rn "four beside it"` finds only this line.
6. Three tests in `note_service_test.dart`:
   - *two notes edited in the same second keep one order* — `seedNote`
     both at one `DateTime.now()`, inserted `second` then `first`, read
     `lastEdited` twice, then once more at `NoteSortDirection.ascending`;
     all three reads `[first, second]`.
   - *two notes created in the same second keep one order* — the same
     pair under `dateCreated`, both directions.
   - *two notes trashed in the same second keep one order* — insert both
     with `trashedAt` and `updatedAt` set to one stamp (a direct
     `NotesCompanion.insert`, not `service.trash`, which stamps
     `DateTime.now()` per note and could straddle a second boundary),
     read `watchTrash` twice.
7. Run the full frontend suite. A test elsewhere that reads `watchNotes`
   over same-second notes and asserts a **position** was getting that
   position by accident; if one now fails, the ordering it expected is
   the thing this task made deterministic — fix the expectation, do not
   weaken the terms.
8. Mutation-check the three new tests: remove the `id ASC` you just
   added and confirm each fails; flip it to `desc` and confirm the
   ascending-direction assertions fail. A tie-break test that passes
   without the tie-break has proved nothing.

## Boundaries

- **`_termsFor`'s `title` and `manual` arms do not move.** The title
  order's `title_folded = '' ASC` bucket, its `updated_at DESC` tail and
  its closing `id ASC` are `B008`'s, and `manual`'s `rank ASC, id ASC` is
  `F026`'s. Both are covered by tests that assert by position.
- **The `pinned DESC` term stays first and stays literal**, in every
  order and every direction.
- **The direction reaches the axis and nothing else.** Do not derive the
  new term's mode from `direction`; write `OrderingTerm.asc(t.id)`.
- **No schema change**: no new column, no index on `updated_at` or
  `created_at`, no migration, no `build_runner` run. If the diff touches
  `frontend/lib/database/` the task has left its scope.
- **No write path changes.** `DateTime.now()` stays the stamp; nothing
  about how a batch writes is this task's business.
- **`NoteService`, the cubits, the sheet and the widgets are not
  touched.** This is two queries in the repository.
- **`frontend/doc/architecture/trash.md` is left alone.** It does not
  state an order, so nothing in it becomes false.
- **No ADR.** Nothing here reaches past the notes list; the trap in
  `notes-list.md` is where this is recorded.

## Definition of done

From `frontend/`, except the last:

```sh
fvm dart format .                                   # no diff left behind
fvm flutter analyze                                 # No issues found
fvm flutter test                                    # all green, see below
grep -c "OrderingTerm.asc(t.id)" lib/notes/data/note_repository.dart   # 5
git diff --stat -- lib/database lib/_gen            # empty
cairn arch check                                    # no findings
```

`fvm flutter test`: `test/integration/live_backend_sync_test.dart` fails
eleven times with `ApiException(401)` on a machine where a backend is
reachable but not authenticated against — pre-existing, recorded in
`F059`'s result. If those eleven appear, confirm they are not this change
by stashing the working tree and running that file alone. Everything
under `test/notes` must be green with nothing stashed.

`grep -c` expects 5: `manual`, `lastEdited`, `dateCreated`, `title`,
`watchTrash`.

## Risks

| Risk | What would show it |
|---|---|
| An existing test asserted a position it only had by accident, and now flips | a failure in `test/notes` naming an order — read step 7 before touching the terms |
| The new term is written with the direction's `axis` mode | the ascending-direction assertions in the new tests fail |
| The tie tests pass without the fix, because SQLite happened to return insertion order | step 8's mutation check; the ids are seeded in reverse for exactly this reason |
| The trap's anchor is referenced somewhere the rename would break | `grep -rn "four beside it\|a-direction-reverses"` — one hit, the heading itself |
| A same-second run is now stable but arbitrary, and a user reads it as an order | accepted, and the reason is in the description: stable is the whole job of a tie-break |
