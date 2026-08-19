# Seed past a page of devices sharing one enrolment instant

# Abstract

A tied enrolment instant leaves the tail of a page with no cursor, forever

# Context

`DeviceCursorReconciler.seedMissingCursors` pages through
`DeviceDirectory.enrolledSince(since, batchSize)` and resumes each page from
the `created_at` of the last device it saw. When a full page's rows all bear
the *same* instant there is no later point to resume from, so the pass takes
the only safe option it has and stops:

```kotlin
val oldestUnseen = page.last().enrolledAt
if (oldestUnseen == since) {
    // A full page all bearing one instant: there is no later
    // point to resume from, so leave the watermark alone and let
    // the next pass retry rather than skip the tail.
    logger.warn("seeding stalled at {} -- more than {} devices share one enrolment instant", ...)
    return seeded
}
```

Resuming from `since` again would loop; advancing past it would skip the
tail silently. It does neither — but the next pass starts from the same
watermark, reads the same page, and stops at the same row. **The tail is
never seeded, on any pass.** The retry the comment promises cannot succeed,
because nothing about the input changes between passes.

The bound is `keepclone.sync.maintenance-batch-size` (500) devices sharing
one `created_at`. That column is written by `Instant.now()` at entity
construction and stored as `timestamptz`, so the tie has to be inside one
microsecond.

## What it costs today

Less than it did before `U003`, and the difference matters for judging this.

A seeded cursor exists for one device: the one that enrolled, pushed records
it created, and has never pulled. Every other device seeds its own row on
its first pull. Before `U003`, an unseeded device of that kind could have a
tombstone collected out from under it. Since `U003`, `collectTombstones`
confirms an empty cursor set against `auth/` before collecting, so such an
account collects **nothing** instead — the fail-safe holds and no data is
lost. What remains is that the account accumulates tombstones and never
sheds them, which is the same end state `U003` set out to remove, reached
by a different road.

So this is a liveness defect behind a correctness guard, not a data-loss
defect.

## Why it has not bitten anyone

500 enrolments inside one microsecond does not happen to a self-hosted
personal notes account. This is a bug found by reading, reproduced
deliberately, and never observed. That is the honest framing, and it is
why the open question below is whether to write code at all.

# Goal

Resume the seeding pass by `(created_at, device_row_id)` instead of
`created_at` alone, so a tied instant can be walked through and the stall
branch is deleted rather than documented.

Settled with the maintainer on 2026-08-19: the state is unreachable in
practice and the fix is cheap, and leaving it means keeping a comment that
promises a retry which provably cannot happen. Accepting and documenting it
was the alternative and was rejected on that ground.

Not in scope: the collect-side behaviour. `U003` settled that, and the
fail-safe it installed is what makes this a liveness question rather than a
correctness one — it is why this task is not urgent, not why it is skipped.

# Acceptance Criteria

- A page of devices sharing one `created_at`, larger than the batch size,
  is fully seeded — the pass gets past the tie rather than stopping at it.
- Driven through `SyncMaintenance.run()`, the way
  `TombstoneCollectionTest` already drives the collect side, with the batch
  size lowered by configuration rather than by enrolling 500 devices.
- The account in that state collects its delivered tombstones again on a
  later pass, which is the observable consequence and the reason to care.
- `backend/doc/architecture/tombstone-collection.md`'s trap section, "The
  seeding step can stall, and collection has to survive it", is **deleted**
  — a trap that stopped being true is deleted, per
  `doc/architecture/traps/schema.yml`. The reason collection still confirms
  an empty cursor set against `auth/` survives it and stays in the bullet
  above it: a device that enrols between the seed step and the collect step
  of the same pass has no cursor either.
- `TombstoneCollectionTest`'s "a device the seeding step cannot reach still
  holds a tombstone" keeps passing. It guards the collect-side fail-safe,
  not the stall, and it must not be deleted along with the stall.
- No schema change and no client change.

# Settled during preparation

- **Fix it rather than document it** (maintainer, 2026-08-19). See Goal.
- **The resume key is `(created_at, device_row_id)`**, and
  `DeviceDirectory.enrolledSince` grows a nullable `afterDeviceRowId`
  rather than gaining a sibling method. ADR-0025's port table keeps the
  same number of rows; one row changes shape. The nullable-keyset
  parameter is the shape `DeviceCursorsRepository.deviceIdsAfter` already
  uses in this codebase.

# Evidence

- `DeviceCursorReconciler.seedMissingCursors` — the `oldestUnseen == since`
  branch, and the warning it logs.
- `backend/doc/architecture/tombstone-collection.md` — "The seeding step can
  stall, and collection has to survive it", written by `U003`.
- `U003`'s `50-result.md`, Follow-up — where this was named and deferred,
  and why its plan put it out of scope.
- `TombstoneCollectionTest` — "a device the seeding step cannot reach still
  holds a tombstone" reproduces the state this task would remove.
