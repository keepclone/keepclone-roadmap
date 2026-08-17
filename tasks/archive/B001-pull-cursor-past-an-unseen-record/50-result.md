# Result

## Commit

```
fix(sync): read the high-water mark before pull's page of rows

pull issued its two reads in the order rows-then-mark, in one READ
COMMITTED transaction and without the advisory lock push takes. Each
statement sees its own snapshot, so a push committing between them was
excluded from the page and counted by the mark: the returned cursor
landed past a row that was never delivered, and because a cursor only
moves forward, no later pull could ask for it again. The change was lost
for good.

The mark is now read first. It can then only be stale, never ahead --
sequences are allocated under push's advisory lock, so a committed mark
of M means every row up to M is already visible to the query that
follows. A push landing between the reads is either in the page or above
the cursor. pull deliberately does not take the lock itself: it buys
nothing more and would serialise a read each device repeats every five
seconds against every write.

PullCursorRaceTest commits a real push at exactly that point through a
seam in ChangeLogStore, so the interleaving is produced rather than raced
for, and covers the empty page -- the branch a caught-up device takes
every five seconds -- separately, because it skips to the mark instead of
to the last row read.
```

## Summary

`SyncService.pull` returns a cursor that never passes a row the same call
did not deliver. The fix is the order of two reads and nothing else: no
schema change, no new lock, no change to the wire contract or to any client.

Why the early read rather than `pg_advisory_xact_lock`, which the task left
open: `maxSeq` reads `accounts.next_seq`, the counter `push` increments
inside its lock, so allocation order equals commit order and the mark is
monotonic regardless of purges. A mark of `M` read at the start of the
transaction is therefore a value every row up to `M` has already committed
behind — stale at worst. The lock would give the same guarantee and, unlike
the read, would make every push wait behind a poll that runs every five
seconds per device.

One detail the goal did not spell out: the drained-page branch returns
`maxOf(lastDelivered, highWaterMark)`, not the mark alone. A push that
commits between the reads can still make it into the page, and clamping to
the older mark would hand back a cursor below rows the caller already holds
and redeliver them next time — correct, but wasteful.

## Changes

**Changed**

- `backend/src/main/kotlin/.../sync/SyncService.kt` — `pull` reads the
  high-water mark before the page, and the drained branch stops at
  `maxOf(lastDelivered, highWaterMark)`. The KDoc states the guarantee the
  cursor makes; the comment states why the order is the mechanism and why
  the lock was not.
- `backend/doc/architecture.md` — the read order joins the load-bearing
  details, next to the advisory lock whose read-side counterpart it is
  ("Three details" is now four). The API section's cursor bullet says the
  cursor keeps advancing *but never past an undelivered row*.
- `backend/tool/smoke_test.py` — one check, "the cursor stops at the last
  snapshot delivered", and the module docstring names it.

**New**

- `backend/src/test/kotlin/.../sync/PullCursorRaceTest.kt` — two tests over
  the HTTP API, plus the seam that makes the interleaving deterministic: a
  `@Primary` `ChangeLogStore` subclass that runs a registered action right
  after the row query. That point sits between `pull`'s two reads whichever
  order they are issued in, so the same test describes the bug and the fix.
  The interleaved push runs on a thread of its own — on the calling thread
  it would join the pull's transaction instead of committing beside it.

## Tests

`./gradlew test`: **73 tests, 0 failures, 0 skipped** (was 71).

The two new cases were written first and **failed against the unchanged
service** — cursor `2` returned while `seq 2` had not been delivered — in
both the non-empty and the empty-page shape. After the fix both pass, and
the finished test was re-checked by swapping the two reads back: both fail
again, so it is pinned to the ordering rather than to something incidental.

`tool/smoke_test.py` against `docker compose up --build -d`: **49/49 checks
passed**, including the new one. The smoke test cannot force the
interleaving from outside the server, so it pins the observable half of the
guarantee deterministically; the race itself belongs to the Testcontainers
test, which owns a seam.

## Documentation Updates

`backend/doc/architecture.md` only, as described under Changes. The root
`doc/architecture.md` needed nothing: it describes the cursor contract,
which is unchanged — what changed is how the backend keeps it. No ADR is
affected either. ADR-0012's reasoning about allocation order under the
advisory lock is what makes the early read safe; the fix leans on that
decision rather than revising it.

## Follow-up

Nothing is blocked and nothing was left out.

- **`T010`** renames `accounts.next_seq` to `last_seq`. It touches
  `ChangeLogStore.maxSeq`, which this task made load-bearing in a second
  place — the doc paragraph added here names the column by its behaviour
  ("the counter `push` increments"), so the rename stays a rename.
- **The seam is per-test, not shared.** `InterleavingChangeLogStore` lives
  inside `PullCursorRaceTest`. If a second test ever needs to interleave a
  commit, it belongs in `support/` — a seam in production code would not.
