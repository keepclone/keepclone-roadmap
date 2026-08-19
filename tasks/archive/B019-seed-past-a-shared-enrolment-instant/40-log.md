# Log

## One file the plan did not name had to change

`SyncService.collectTombstones`'s KDoc cited "the seeding stall in
[DeviceCursorReconciler.seedMissingCursors]" as one of the two reasons an
empty cursor set is confirmed against `auth/`. `U003` wrote that line; this
task deletes the thing it points at.

Not in Files to Modify, and left alone it would have been a KDoc naming a
mechanism that no longer exists — the exact drift the plan's step 7 and 8
were written to prevent, one file further along. Corrected in the same pass:
the surviving reason, a device enrolling between the seed step and the
collect step, replaces it. The plan's Boundaries do not cover
`SyncService.kt`, and the change is a doc correction with no behavioural
part, so this stays inside the scope the plan drew rather than widening it.

**Neither gate grep would have caught it.** The plan's gate looks for
`"seeding stalled"` — the log message's wording — under `backend/src/`, and
for `"seeding step can stall"` in one named documentation file. The KDoc
says "the seeding stall", which is a third wording and matches neither. It
turned up only because a wider `grep -rn "seeding stall" backend/ doc/` was
run by hand.

So the gate gained a line: `grep -rn "seeding stall" backend/ doc/`, which
subsumes both of the narrow ones by matching the stem. A gate that names the
exact string the code happens to use tests the string, not the claim.

## Why the test uses five devices and a date in 2030

Both come from the plan's Risks and both were confirmed the hard way rather
than assumed, by running the new test against the old loop.

**Five, not three.** The unfixed pass reads one page, moves `since` to the
tied instant, reads a *second* page and only then stops — so it seeds
between one and two pages' worth. Postgres orders equal keys arbitrarily, so
which rows those are is not fixed either. At batch size two, three tied
devices can therefore all get seeded by luck and the test passes against the
bug. Five cannot.

**2030, not the present.** `enrolledSince` is account-blind and the suite
shares one database, so any instant in the present has other tests' devices
around it. A far-future tie is a window only this test's devices fall in. A
far-past one is the opposite trap: every device the suite ever enrolled
sorts after it and lands in the pages.

Both were checked by reverting the loop to its old shape: both new tests
fail, which is what makes them evidence rather than decoration.

## The watermark is global, and a failing test would strand it

`sync_maintenance` holds one row for the whole database, and this test moves
it to 2030 on purpose. A completed pass writes `now` back itself, so the
successful path cleans up — but a failure between the two would leave every
later test's seed window starting in 2030 and finding nothing, and that
failure would surface somewhere else entirely.

Hence the `@AfterEach`. It is not defensive tidiness: without it, one broken
assertion in this class turns into a confusing cascade in classes that have
nothing to do with it.
