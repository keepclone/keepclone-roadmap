# Analysis

Position 5 of 34 in the v1 execution order.

The worst data-loss path in the system, and the only one where a record is
never delivered at all. Backend-only and independent, so it can run
alongside client work.

Reading the two statements settles the choice of mechanism. `maxSeq` reads
`accounts.next_seq`, the counter `push` increments under the advisory lock,
so the mark is monotonic and untouched by purges. Sequences are therefore
allocated in commit order, and a committed mark of `M` means every row up to
`M` is already visible. Reading the mark *first* is then safe: it can only
be stale, never ahead of the page that follows. Taking `pg_advisory_xact_lock`
in `pull` would buy the same guarantee at the price of serialising a read
each device repeats every five seconds against every write.

# Implementation Strategy

Write the interleaving test first and confirm it fails, then reorder the two
reads.

The race lives between `pull`'s two reads, so the test needs a seam exactly
there: a hand-written `ChangeLogStore` subclass, registered `@Primary`, that
runs a registered action right after the row query returns. That point lies
between the two reads whichever order they are issued in, so one test
describes both the bug and the fix. The interleaved push has to run on a
thread of its own -- on the calling thread it would join the pull's
transaction instead of committing beside it.

# Files to Modify

- `backend/src/main/kotlin/com/keepclone/backend/sync/SyncService.kt`
- `backend/src/test/kotlin/com/keepclone/backend/sync/PullCursorRaceTest.kt`
  (new)
- `backend/doc/architecture.md`
- `backend/tool/smoke_test.py`

# Task Checklist

- [x] Fix the cursor race in SyncService.pull.
- [x] Read the account high-water mark BEFORE the row query, and state the
      choice and its reason in the code and in backend/doc/architecture.md.
- [x] Add a Testcontainers test that commits a push between a pull's two
      reads and asserts the returned cursor never exceeds the highest seq
      actually delivered; cover the empty-page case too, which has the same
      shape.
- [x] Run `./gradlew test`.

# Risks

The diagnosis is a plain READ COMMITTED property and is solid, but it has
not been reproduced under load. Write the interleaving test first, and
confirm it fails before the fix.
