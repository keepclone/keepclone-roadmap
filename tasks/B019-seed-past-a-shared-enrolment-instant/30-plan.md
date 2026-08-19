# Analysis

## The loop, and where it cannot advance

`DeviceCursorReconciler.seedMissingCursors` pages by enrolment time and
resumes from the last row it saw:

```kotlin
val page = devices.enrolledSince(since, batchSize)
page.forEach { seeded += deviceCursors.seed(it.deviceRowId, it.accountId) }

if (page.size < batchSize) { recordDevicesSweptThrough(startedAt); return seeded }

val oldestUnseen = page.last().enrolledAt
if (oldestUnseen == since) { logger.warn("seeding stalled at ..."); return seeded }
since = oldestUnseen
```

`since` is an `Instant` and nothing else. When a full page's rows all bear
one instant, `oldestUnseen == since` and there is no third option: resuming
from `since` re-reads the same page forever, advancing past it skips the
tail silently. So it returns.

**The comment's promise is false.** "let the next pass retry rather than skip
the tail" reads as recoverable, and it is not: the next pass computes the
same `since` from the same watermark, reads the same page, and stops at the
same row. Nothing about the input changes between passes. That sentence is
half the reason this task exists.

The lower bound is inclusive on purpose — `DeviceDirectory.enrolledSince`
says so — because `created_at` is stamped at entity construction and a row
can commit bearing a timestamp an earlier pass swept past. That property is
kept; it is orthogonal to the tie.

## Why the pass exists at all

Only for the device that enrolled, pushed records it created, and has never
pulled. Every other device seeds its own row on its first pull
(`SyncService.pull` writes the cursor even for an empty page). Since `U003`,
an unseeded device no longer risks losing a tombstone — `collectTombstones`
confirms an empty cursor set against `auth/` first — so the stall costs
liveness, not data. That is why this is a `B` on `v5` and not urgent.

# Implementation Strategy

**Make the resume key total.** `(created_at, device_row_id)` is unique, so
there is always a next row to continue from and the tie is walked through
rather than stopped at. The nullable-keyset parameter shape already exists
in this codebase — `DeviceCursorsRepository.deviceIdsAfter(afterDeviceRowId:
UUID?, limit)` — and this matches it.

The query stops being derivable and becomes a `@Query`, because the filter
is a row comparison rather than a single predicate:

```kotlin
@Query(
    """
    select device from Device device
    where device.createdAt > :createdAt
       or (device.createdAt = :createdAt and device.id > :afterDeviceRowId)
    order by device.createdAt asc, device.id asc
    """,
)
fun findEnrolledAfter(...): List<Device>
```

`afterDeviceRowId` is null on the first page of a pass, which is the
inclusive `>= :createdAt` the overlap window needs. Two shapes are possible
and the plan picks one: keep the existing derived method for the null case
and add the keyset method for the rest. Two small honest queries beat one
query with a null-guarded branch inside JPQL, which JPQL expresses badly.

## Shapes rejected

- **A second port method** (`enrolledSinceAfter(...)` beside
  `enrolledSince(...)`). Rejected: ADR-0025 names "a slice can publish too
  much" as an accepted cost with the port table as the review surface. One
  row changing shape keeps that table the same length; two rows grow it for
  no gain, since no caller wants the tie-blind version.
- **Raising `maintenance-batch-size`.** Moves the threshold, fixes nothing,
  and makes the state harder to reach and therefore harder to test.
- **Seeding the whole tied instant in one unbounded query** on detecting the
  tie. Rejected: ADR-0025 states both directions of this reconciliation are
  "bounded and resumable", and an unbounded read of one instant gives that
  up for the exact case that made it necessary.
- **A single statement doing `insert into sync_device_cursors select ... from
  auth_devices`.** Rejected outright: sync reading auth's table is what
  ADR-0025 exists to forbid.
- **Ordering by `id` alone**, dropping `created_at` from the key. Rejected:
  the watermark window is a time window, and a pass has to be able to say
  "everything enrolled since this moment" to stay cheap.

# Files to Modify

| File | Why |
| --- | --- |
| `backend/.../auth/DeviceRepository.kt` | add the keyset `@Query`; keep the existing derived method for the first page |
| `backend/.../auth/DeviceDirectory.kt` | `enrolledSince` grows a nullable `afterDeviceRowId`; the docstring says why the key is a pair and what null means |
| `backend/.../sync/DeviceCursorReconciler.kt` | carry the resume id beside the instant; **delete the stall branch and its warning** |
| `backend/.../sync/DeviceCursorSeedingTieTest.kt` | new: the tie, reproduced and walked through |
| `doc/adr/0025-...md` | the `enrolledSince` port row changes shape; `## Revisions` entry and `revised:` gains 2026-08-19's successor date |
| `backend/doc/architecture/tombstone-collection.md` | delete the "The seeding step can stall" trap section; keep the two-source bullet, restating the reason that survives |
| `backend/.../sync/TombstoneCollectionTest.kt` | two comments name the stall as the reason and must stop doing so — see Boundaries, the test itself does not change |

# Task Checklist

1. `cairn context` on `DeviceCursorReconciler.kt` and `DeviceDirectory.kt`.
2. Add the keyset query to `DeviceRepository`, and widen
   `DeviceDirectory.enrolledSince` with a nullable `afterDeviceRowId`.
3. In `DeviceCursorReconciler`, track `afterDeviceRowId` beside `since`, set
   both from `page.last()`, and delete the `oldestUnseen == since` branch
   together with its `logger.warn`. Check whether `logger` is still used;
   remove the field if it is not.
4. Write `DeviceCursorSeedingTieTest` — see Risks for the two ways this test
   goes wrong.
5. `cd backend && ./gradlew test --tests '*DeviceCursor*'` while iterating.
6. ADR-0025: change the `enrolledSince` row in the port table, add a
   `## Revisions` entry saying the resume key became a pair and why, and
   append the date to `revised:`.
7. `tombstone-collection.md`: delete the stall trap section. In the bullet
   above it, keep the two-source rule and restate the surviving reason —
   a device that enrols between the seed step and the collect step of the
   same pass also has no cursor, so an empty set is still confirmed against
   `auth/`.
8. `TombstoneCollectionTest`: correct the two comments that cite the stall
   (`ageOutOfTheSeedWindow`'s docstring, and the assertion comment in *a
   device the seeding step cannot reach still holds a tombstone*). The test
   stays: a device aged past the seed window is still one seeding cannot
   reach, which is the state it manufactures.
9. Run the done gate.

# Boundaries

- **`TombstoneCollectionTest`'s "a device the seeding step cannot reach
  still holds a tombstone" is not deleted.** It guards the collect-side
  fail-safe `U003` installed, not the stall, and it still passes: it forces
  its state with `deviceCursors.forget(...)` and an aged `created_at`, which
  this task does not make unreachable. Deleting it as obsolete is the
  specific mistake this boundary exists to prevent. Only its comments change.
- **The inclusive lower bound stays inclusive.** `enrolledSince`'s docstring
  argues it, and `created_at` being stamped before commit is why. The keyset
  makes the *tie* exclusive; it must not make the window exclusive.
- **`seed` stays `insert ... on conflict do nothing`.** Re-seeding is free
  and the overlap window depends on it. Do not "optimise" it into an upsert;
  `DeviceCursorReconciliationTest` has a test named for exactly that failure.
- **No schema change.** `created_at` needs no index for this: the existing
  scan is the same shape with one more `order by` column, and the table is
  devices, not snapshots.
- **`forgetRevokedDevices` is not touched.** It pages by id already and has
  no tie to break.
- **The collect side is not touched.** `SyncService.collectTombstones` keeps
  asking `hasDevices`. This task removes one reason that question matters,
  not the question.
- **No frontend change, no new endpoint**, so no `backend/tool/smoke_test.py`
  check — the pass is scheduled and has no HTTP surface.

# Definition of done

```sh
cd backend && ./gradlew test          # all green; needs a Docker daemon
cairn adr check                       # the decision graph is still well-formed
cairn arch check                      # the registries still describe the code
grep -rn "seeding stall" backend/ doc/    # returns nothing -- matches the
                                         # stem, so it catches the log
                                         # message, the trap heading and any
                                         # prose naming the mechanism
git status --porcelain frontend/      # empty
git status --porcelain backend/src/main/resources/db/migration/   # empty
```

# Risks

- **The obvious version of the new test is non-deterministic, and will pass
  against the unfixed code.** With N tied devices and batch size B, the
  unfixed pass reads page one (B rows), sets `since` to the tied instant,
  reads page two (B rows again — *and Postgres gives no stable order for
  equal keys, so it may be a different B*), then stalls. It therefore seeds
  somewhere between B and 2B distinct rows. A test with N=3 and B=2 can seed
  all three by luck. **Use N > 2B** — five tied devices at batch size two —
  so the unfixed code cannot seed them all however the ties fall.
- **Devices other tests left behind are in the same window.** `enrolledSince`
  is global, not per account, and the suite shares one Postgres. Stamp the
  tied devices at a distinctive instant no other row can reach — a far-future
  one, e.g. `2030-01-01T00:00:00Z` — and set the watermark with
  `DeviceCursorsRepository.recordDevicesSweptThrough(tie + seedWindowOverlap)`
  so `since` lands exactly on the tie. Then the page contains only this
  test's devices and the first iteration is already the stalling one. A
  far-*past* instant does the opposite: every device the suite ever made
  sorts after it and lands in the pages.
- **`maintenance-batch-size` is shared by all three steps of the pass.**
  Overriding it to 2 via `@SpringBootTest(properties = [...])` — the idiom
  `InactiveDeviceSignOutTest` and `ClosedRegistrationApiTest` already use —
  also shrinks the sweep and the collector's pages. Both page correctly, so
  this costs round trips and nothing else. It does mean a second Spring
  context, which is why this is a new class rather than a case added to
  `DeviceCursorReconciliationTest`.
- **`Limit` on a `@Query` method.** Spring Data JPA supports it, but if the
  declared query ignores it the page never shrinks and the loop does not
  terminate — a hanging test, not a failing one. If that happens, take
  `Pageable` (`PageRequest.of(0, limit, ...)`) instead; do not paper over it
  by slicing in Kotlin, which would read a full table per page.
- **ADR-0013's 2026-08-19 entry names "the documented stall in the seeding
  step"** as an example of why the collect-side fail-safe matters. It is a
  dated entry and is not rewritten; its argument survives on the other
  example. Step 7 keeps that surviving example in `tombstone-collection.md`
  so the reference still lands somewhere that explains it.
