# Result

## Commit

```
fix(notes): keep two notes edited in one second in one order

The two date orders ordered by their column and nothing else, and both
columns are stored to the second. Every batch on the multi-select bar
writes its selection inside one transaction, so colouring or trashing
five notes at once lands five identical stamps -- and with no term under
the axis SQLite was free to return that run in any order, and to decide
again on every emission. The cards swapped for no reason the user could
see, under the order the list opens in.

Both date orders and the trash now close on `id ASC`, the tie-break the
title order and the manual order already carried. It is literal, so a
direction still reverses only the column its order is named after.

Closes B021
```

## Summary

`lastEdited`, `dateCreated` and `watchTrash` each gained a closing
`OrderingTerm.asc(t.id)`. Three ordering terms, three regression tests,
and the two places that described the terms by counting them.

The tie is reachable by an ordinary gesture, not by a coincidence:
`setPinned`, `setColourOfAll`, `addLabelToAll` and `trashAll` each loop
the single-note write inside one transaction, and every write stamps
`updated_at = DateTime.now()`. A selection therefore shares one stamp, a
drift stream re-runs on any write to the tables it reads, and the run was
free to come back in a different order every time.

Nothing else about the four orders moved: `pinned DESC` is still first
and still literal, the untitled bucket, the title order's tail and
`manual`'s pair are untouched, and no schema, index or write path was
involved.

## Changes

| File | What it now does |
|---|---|
| `frontend/lib/notes/data/note_repository.dart` | `_termsFor`'s `lastEdited` and `dateCreated` arms and `watchTrash`'s `orderBy` each close on `id ASC`. `_termsFor`'s doc comment states the shared closing term and the three separate reasons every order needs one, instead of counting the title order's terms; `watchTrash`'s says why a batch delete needs it. |
| `frontend/doc/architecture/notes-list.md` | The trap "A direction reverses one ordering term, and the **ones** beside it are not it" — renamed off the count, carrying the four orders' terms as a block, and naming `id ASC` as the term every order ends on and no direction reaches. |
| `frontend/test/notes/note_service_test.dart` | A `the two date orders` group with three tie tests, and a `seedTrashedNote` helper beside `seedNote`. |

## Tests

From `frontend/`:

```
fvm dart format .        no diff left behind
fvm flutter analyze      No issues found
fvm flutter test         +1348 ~11, all tests passed
cairn arch check         no findings
grep -c OrderingTerm.asc(t.id) lib/notes/data/note_repository.dart   5
git diff --stat -- lib/database lib/_gen                             empty
```

The 11 skips are `test/integration/live_backend_sync_test.dart`, which
skips itself when no backend is reachable; run alone here it reports "All
tests skipped". The eleven `ApiException(401)` failures the plan warned
about did not appear — that machine had a backend up and unauthenticated,
this one has none — so nothing had to be stashed to tell them apart.

Three tests added, each seeding its pair in reverse so the order it comes
back in cannot be the order it went in, and reading twice so a tie broken
either way shows up as a swap between emissions:

- *two notes edited in the same second keep one order* — `lastEdited`,
  read twice descending and once ascending
- *two notes created in the same second keep one order* — the same under
  `dateCreated`
- *two notes trashed in the same second keep one order* — inserted
  trashed at one stamp rather than through `trashAll`, which stamps
  `DateTime.now()` per note and could straddle a second boundary

**Mutation-checked**, three ways (`40-log.md` has why the plan's own two
were not enough):

| mutation | what failed |
|---|---|
| the three terms removed | all three tests |
| the `id` mode derived from `direction` | both date tests; the trash test passed, correctly — `watchTrash` has no direction |
| the `id` mode inverted against the axis | only the ascending assertion, `note_service_test.dart:585` |

No existing test had to change: nothing outside the new group asserted a
position over notes sharing a stamp, so nothing was getting one by
accident.

## Documentation

- `notes-list.md`'s ordering trap, and both doc comments in
  `note_repository.dart`, updated in this pass. `grep -rn "four beside
  it"` found one hit before the rename and none after; nothing referenced
  the derived anchor.
- `frontend/doc/architecture/trash.md` deliberately left alone — it states
  no order, so nothing in it became false.
- No ADR. Nothing here reaches past the notes list, and the trap is where
  the rule already lives.

## Follow-up

None. `F060` (shortening the rank strings reordering grows) is the only
open work in these terms and is unrelated to the tie-break.
