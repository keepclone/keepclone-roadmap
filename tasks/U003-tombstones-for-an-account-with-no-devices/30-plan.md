# Analysis

## What the code does today

`SyncMaintenance.run()` is three steps in one daily pass:

```
seed    DeviceCursorReconciler.seedMissingCursors()   auth -> sync
sweep   DeviceCursorReconciler.forgetRevokedDevices() auth -> sync
collect TombstoneCollector.collectEverywhere()        per account
```

`collectEverywhere` takes its candidates from the log
(`SnapshotsRepository.accountsWithTombstonesAfter`) and calls
`SyncService.collectTombstones(accountId)` per account, each in its own
transaction under that account's advisory lock. That method is where the
question lives:

```kotlin
snapshots.lockAccount(accountId)
val lowest = deviceCursors.lowestCursor(accountId) ?: return 0
return snapshots.purgeDeliveredTombstones(accountId, lowest)
```

`lowestCursor` is deliberately an ordered `limit 1` rather than `min(...)`,
so "no rows" arrives as an empty result and not as a row holding null --
the two states are distinguishable, and only the code above collapses them.

## Why the empty set is currently unreachable in the right way

`sync_device_cursors` has no row for an account when auth has no device on
it: `signOutInactive` deletes the device rows after 90 days of silence, and
the next sweep drops the cursors behind them. From then on
`collectTombstones` returns 0 on every pass, forever.

## Why collecting is safe, and where the residual hazard is

Every device that can arrive at a deviceless account is already handled by
the client (`AuthService._reconcileLocalData`):

| local database bound to | what enrolment does | tombstone matters? |
| --- | --- | --- |
| nobody | first enrolment, nothing to reconcile | no, nothing local |
| another account | wiped | no |
| this account | rejoin: forget cursor, re-read from 0 | no, absence is used |

The third row is `RejoinReconciler`: the set difference of `record_heads`
minus what a complete re-read delivered. ADR-0003 and ADR-0013 (both
revised 2026-08-12) say in as many words that a tombstone may have been
collected while the device was away, and that absence is the evidence.

The one device the tombstone still does something for is the one that
enrolled, pushed records it created, and has never pulled -- it is not a
rejoin, so it runs no set difference, and it would keep a local copy of a
record another device purged. `seedMissingCursors` exists for exactly that
device. It reaches it on the pass after it enrols, with two gaps:

- a device that enrols between this pass's seed step and its collect step;
- the documented seeding stall -- a full page of devices sharing one
  enrolment instant leaves the watermark alone and skips the tail on every
  later pass too (`DeviceCursorReconciler.seedMissingCursors`, the
  `oldestUnseen == since` branch).

Both are closed by asking `auth/` rather than trusting the absence of a
cursor row.

## What the documentation claims today

- `backend/doc/architecture/tombstone-collection.md`: "**No cursors at all
  means collect nothing.** That is the fail-safe" -- the claim this task
  revises.
- ADR-0003 and `backend/doc/architecture/authentication.md`: ninety days
  "is therefore also the ceiling on how long a deleted note's tombstone can
  survive". False today; **true once this lands**, so neither needs a
  correction, only a check.
- ADR-0013 lists "a tombstone that is never collected" as a rejected
  alternative. The deviceless account is the last place it is still in
  force.

# Implementation Strategy

**Collect, and let `auth/` be the one that says the account is deviceless.**
Both halves were settled with the maintainer during preparation.

An empty cursor set is read as the minimum over an empty set -- every
tombstone delivered everywhere -- but only when `auth/` confirms the
account holds no device. Where the two disagree (no cursor, but auth still
has a device) the fail-safe stands unchanged and nothing is collected: that
disagreement is precisely the "a lookup that went wrong" case the early
return was written for, and it is now separated from the case it was
accidentally answering.

`sync -> auth` already goes through `DeviceDirectory`, which the sync slice
registry already permits. It gains a third question, shaped like the two
it has -- a boolean about one account the caller already named, which
cannot be turned into "give me everything".

## Shapes rejected

- **Trust the empty cursor set, no new port.** Cheapest, and defensible:
  the pass seeds before it collects, so a device auth holds normally has a
  cursor by then. Rejected because it inverts the documented fail-safe --
  a bug in the sweep or the seeding stall above turns into "purge every
  tombstone on this account" rather than "collect nothing".
- **A time-based rule** (drop a tombstone older than N days regardless of
  cursors). Rejected: ADR-0013 keeps GC sequence-based on purpose --
  "the GC condition is sequence-based, so no clock is needed" -- and this
  would change the promise for every account, not just the deviceless one.
- **A `DeviceRevoked` event, an FK with `on delete cascade`,
  `orphanRemoval`.** All three were considered and rejected by ADR-0025;
  nothing here reopens them.
- **A dedicated `purgeAllTombstones(accountId)` repository method.**
  Rejected as a near-duplicate delete. `purgeDeliveredTombstones(accountId,
  Long.MAX_VALUE)` says the same thing and says *why* it is that value:
  the minimum over an empty set is +infinity.
- **Putting the decision in `TombstoneCollector`.** Rejected: the collector
  would have to learn that the cursor set was empty, which only
  `SyncService` can see. Keeping it beside `lowestCursor` keeps one place
  that reasons about the cursor set.
- **Deleting the account's data outright when it is deviceless.** Out of
  scope and wrong: `doc/recovery.md` promises the notes survive until a new
  device enrols with the recovery kit. Only tombstones are dropped here.

# Files to Modify

| File | Why |
| --- | --- |
| `backend/.../auth/DeviceRepository.kt` | `existsByAccountId(accountId)` -- a derived query, no entity loaded |
| `backend/.../auth/DeviceDirectory.kt` | publish `hasDevices(accountId)`, documented like its siblings: one account the caller named, a boolean back |
| `backend/.../sync/SyncService.kt` | inject `DeviceDirectory`; the null branch of `collectTombstones` asks it and collects everything when the answer is no |
| `backend/.../sync/TombstoneCollectionTest.kt` | the two new cases; `apiKey` becomes a field so a third device can enrol mid-test |
| `doc/adr/0013-deletion-via-tombstone-and-purge.md` | Revisions entry + `revised:` date: what an empty device set means and why it is safe |
| `doc/adr/0025-backend-slices-own-their-tables.md` | the port table gains the third `sync -> auth` row; a one-line Revisions entry and `revised:` |
| `backend/doc/architecture/tombstone-collection.md` | the third bullet is now wrong; it becomes the two-source rule |
| `backend/doc/slices/sync/meta.yml` | the `why:` under `may_depend_on: auth` names two questions; it now names three |
| `doc/architecture/deletion.md` | "once every active device's cursor is past it" has no stated answer for zero devices; one clause fixes that |

# Task Checklist

1. `cairn context` on `SyncService.kt` and on `DeviceDirectory.kt` before
   touching either.
2. Add `existsByAccountId` to `DeviceRepository` and `hasDevices` to
   `DeviceDirectory`, with the docstring saying why the shape is a boolean
   about a named account.
3. In `SyncService`, take `DeviceDirectory` in the constructor and split
   the null branch out:

   ```kotlin
   val lowest = deviceCursors.lowestCursor(accountId)
       ?: return collectFromDevicelessAccount(accountId)
   ```

   with the private helper returning 0 when `devices.hasDevices(accountId)`
   and purging to `NO_DEVICE_LEFT_TO_WAIT_FOR` otherwise. Name the constant
   in the file and let its docstring carry the +infinity reading.
4. Rewrite the doc comment on `collectTombstones`: it now states two cases,
   and the fail-safe sentence stays -- attached to the disagreement rather
   than to the absence.
5. Test: *an account whose last device was signed out collects its
   tombstones*. Purge a note through A, pull with A, `goSilent` both
   devices, `signOut.run()`, `maintenance.run()`, then enrol a third device
   from the same API key and assert `tombstonesFromScratch(deviceC) == 0`.
   Asserting through a fresh enrolment is the point: it is
   `doc/recovery.md`'s "lost my only phone" path.
6. Test: *a device the seeding step cannot reach still holds its tombstones
   back*. Purge through A, pull with A and B, `maintenance.run()` once so
   the watermark leaves `epoch` (V1 seeds it there, which would otherwise
   re-seed every device), age both devices' `createdAt` past the one-hour
   seed overlap, `deviceCursors.forget(...)` both cursor rows, then
   `maintenance.run()` again and assert the tombstone is still there. This
   is the documented seeding stall, reproduced.
7. `cd backend && ./gradlew test --tests '*TombstoneCollectionTest*'` while
   iterating; the full suite is the gate.
8. ADR-0013: a Revisions entry dated 2026-08-19 -- the empty cursor set
   reads as delivered, the client contract is why that is safe (naming the
   2026-08-12 entries here and on ADR-0003), and it is confirmed with
   `auth/` rather than inferred. Append the date to `revised:`. Do not
   touch `rationale:` or `alternatives:`; the rejected "tombstone that is
   never collected" stays rejected -- this closes the last case where it
   was in force.
9. ADR-0025: add
   `| sync -> auth | DeviceDirectory.hasDevices(accountId) |` to the port
   table, plus a `## Revisions` entry and `revised: [2026-08-19]`. That
   table is the review surface the ADR says to keep short and true; adding
   the row is keeping it true, not reopening the decision.
10. `backend/doc/architecture/tombstone-collection.md`: replace the third
    bullet with the rule as built -- an empty cursor set collects
    everything only where auth confirms no device, and collects nothing
    when the two disagree.
11. `backend/doc/slices/sync/meta.yml`: extend the `why:` to three
    questions. `via:` already names `DeviceDirectory`, so nothing
    structural changes.
12. `doc/architecture/deletion.md`: one clause on the "goes once every
    active device's cursor is past it" sentence for the empty set.
13. Check `backend/doc/architecture/authentication.md` and ADR-0003: their
    ninety-day ceiling becomes true with this change. Verify, edit only if
    something reads as false.
14. Run the done gate.

# Boundaries

- **`DeviceCursorReconciler` is not touched.** Neither seeding nor the
  sweep changes; the stall is reproduced in a test, not fixed here. Fixing
  it means changing the batching, which is a separate finding.
- **`InactiveDeviceSignOut` and the 90-day threshold are not touched.**
  ADR-0003's r5 is a maintainer preference claim; changing it is an
  escalation, not this task.
- **`lowestCursor` keeps its shape.** The ordered `limit 1` returning an
  empty result rather than a null row is what makes the two states
  distinguishable, and this task depends on that distinction. Do not
  "simplify" it to `min(...)`.
- **No frontend change.** The rejoin re-read and `RejoinReconciler` are
  what make this safe; they are already built and correct. Reading them is
  in scope, editing them is not.
- **No schema change.** `V1__init.sql` and every migration stay untouched.
  `existsByAccountId` needs no new index: `uq_auth_devices_account_device`
  is `(account_id, device_id)`, so `account_id` is its leading column.
- **`DeviceDirectory` gains exactly one question.** ADR-0025 names "a
  slice can publish too much" as an accepted cost with the port table as
  the review surface. Do not add a second method, and do not widen
  `hasDevices` into a count or a list.
- **Only rows with `deleted = true` are ever dropped.** Live snapshots, the
  account row, and auth's rows are not this task's business. Account
  reaping is a different task and ADR-0025 says where it would live.
- **No new endpoint**, so no `backend/tool/smoke_test.py` check: the pass
  is scheduled and has no HTTP surface. The sibling-device rule the sync
  slice doc states is met by the two integration tests.
- **`TombstoneCollectionTest` keeps driving `SyncMaintenance.run()`.** Its
  header says why calling `collectTombstones` alone tests something no
  caller does; both new cases go through the pass.

# Definition of done

```sh
cd backend && ./gradlew test          # all green; needs a Docker daemon
cairn adr check                       # the decision graph is still well-formed
cairn arch check                      # the registries still describe the code
grep -n "means collect nothing" backend/doc/architecture/tombstone-collection.md   # returns nothing
grep -n "hasDevices" doc/adr/0025-backend-slices-own-their-tables.md               # one row
git status --porcelain frontend/      # empty
git status --porcelain backend/src/main/resources/db/migration/                    # empty
```

# Risks

- **The fail-safe is genuinely weakened for one failure mode.** If auth's
  `auth_devices` table were itself wrong -- rows lost, not merely
  unreachable -- both the sweep and `hasDevices` would agree the account is
  deviceless and the tombstones would go. Accepted: the two questions read
  the same table, and no cheaper source exists. What is preserved is every
  failure in *sync's* derived state, which is where the sweep's own logic
  lives.
- **`hasDevices` runs inside sync's transaction**, under the account's
  advisory lock, because `collectTombstones` is `@Transactional` and
  `DeviceDirectory`'s methods are `@Transactional(readOnly = true)` --
  Spring's default propagation joins rather than starting a second one, and
  the inner `readOnly` is ignored when joining. It is one indexed
  `exists`, only for accounts whose cursor set is empty. If it shows up,
  the fix is to ask before taking the lock, not to drop the question.
- **The second test depends on the watermark leaving `epoch`.** V1 seeds
  `devices_swept_through` at `'epoch'`, so without the first
  `maintenance.run()` the seed window covers every device ever enrolled and
  the cursor would be re-seeded, making the test pass for the wrong reason.
  The test comment must say this, or the next reader will delete the first
  `run()` as redundant.
- **ADR-0013 carries a preference claim** (`r4`, owner: user), so
  `doc/adr/00-RULES.md` requires escalation before it is edited. That
  escalation is this preparation session: the maintainer settled both the
  answer and the evidence rule. `r4` itself is untouched.
- **A device enrolling during the pass** still sees a window between the
  seed step and its own account's collect step -- but `hasDevices` closes
  it, since auth holds the row from the moment enrolment commits.
