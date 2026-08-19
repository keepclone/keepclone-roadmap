# Result

## Commit

```
fix(sync): collect the tombstones of an account nobody is waiting on

An account whose last device was signed out kept every tombstone it
had ever made. Collection took the minimum of the account's cursors
and gave up when there were none, which answered two different
states with one rule: sync's own cursor table being wrong, and there
being no device left to advance a minimum at all. So the ninety-day
sign-out inverted its own purpose -- it exists to stop a phone in a
drawer pinning tombstones forever, and signing that phone out made
them permanent.

An empty cursor set now reads as what it is, the minimum over an
empty set, and every tombstone falls below it. Only where auth/
confirms the account holds no device: where the two disagree nothing
is collected, so the fail-safe now hangs on the disagreement rather
than on the absence, and a bug in the orphan sweep or the documented
seeding stall still collects less rather than more.

Safe because no device can arrive at such an account except by
enrolling, and enrolment already re-reads the log from the start and
finds deletions by absence. Only tombstones go; the live snapshots
wait for the recovery kit.

Closes U003
```

## Summary

`SyncService.collectTombstones` returned 0 whenever the account held no
cursor. That early return was written as a fail-safe against a lookup gone
wrong, and it was also — silently — the answer for an account that genuinely
has no device, which is the state `InactiveDeviceSignOut` produces after 90
days of silence once the orphan sweep drops the cursors behind it. Such an
account kept a row per deletion it ever made, forever: the "tombstone that is
never collected" ADR-0013 lists as a *rejected* alternative.

The two states are now separated by asking the slice that owns devices.
`DeviceDirectory` gains a third question, `hasDevices(accountId)`, shaped like
its siblings — one account the caller already named, a boolean back. An empty
cursor set with no device behind it collects everything; an empty cursor set
with a device still enrolled collects nothing, which is where the fail-safe
now lives.

A reviewer wanting one place to look: `SyncService.collectFromDevicelessAccount`
and the two new cases in `TombstoneCollectionTest`.

## Changes

| File | What it now does |
| --- | --- |
| `backend/.../auth/DeviceRepository.kt` | `existsByAccountId` — derived query, no entity loaded, no new index (`uq_auth_devices_account_device` leads with `account_id`) |
| `backend/.../auth/DeviceDirectory.kt` | publishes `hasDevices(accountId)`; the class doc now says why all three shapes refuse to enumerate |
| `backend/.../sync/SyncService.kt` | takes `DeviceDirectory`; the null branch splits into `collectFromDevicelessAccount`, purging to `NO_DEVICE_LEFT_TO_WAIT_FOR` (`Long.MAX_VALUE`, named for the +infinity reading). The `collectTombstones` doc states both cases and attaches the fail-safe to the disagreement |
| `backend/.../sync/TombstoneCollectionTest.kt` | two new cases; `apiKey` and a third device id are fields, and `ageOutOfTheSeedWindow` is a new helper |
| `doc/adr/0013-...md` | the numbered list's purge item gains the empty-set clause; Revisions entry for 2026-08-19: what an empty device set means, why the client contract makes it safe, that it is confirmed with `auth/`, and what is given up. `revised:` extended. `rationale` and `alternatives` untouched |
| `doc/adr/0025-...md` | port table gains `sync -> auth  DeviceDirectory.hasDevices(accountId)`; Revisions entry and `revised: [2026-08-19]` |
| `backend/doc/architecture/tombstone-collection.md` | the "no cursors at all means collect nothing" bullet is now the two-source rule; a new `trap:` section on the seeding stall and why collection has to survive it |
| `backend/doc/slices/sync/meta.yml` | the `why:` under `may_depend_on: auth` names three questions |
| `doc/architecture/deletion.md` | the empty device set is stated as the same rule over an empty set, with why signing the last device out does not strand its tombstones |

## Tests

```sh
cd backend && ./gradlew test     # BUILD SUCCESSFUL -- 108 cases, 0 failures
cairn adr check                  # no findings
cairn arch check                 # no findings
```

Two new cases in `TombstoneCollectionTest`, both driven through
`SyncMaintenance.run()` rather than by calling the collector:

- **an account with no device left has its tombstones collected** — purge
  through A, pull with A, both devices go silent, `signOut.run()`,
  `maintenance.run()`, then a third device enrols on the same API key and
  pulls from `0`. It sees no tombstone. Asserting through a fresh enrolment
  is the point: it is `doc/recovery.md`'s "lost my only phone" path, and the
  only way back into a deviceless account.
- **a device the seeding step cannot reach still holds a tombstone** — the
  documented seeding stall reproduced. One pass to move the watermark off the
  epoch, both `created_at` values aged past the seed overlap, both cursor rows
  forgotten, then a second pass. Auth still holds both devices, so nothing is
  collected.

Each was run against an implementation that should break it, and did: the
pre-change early return fails the first, and dropping the `hasDevices` check
fails the second. `40-log.md` records both, and why the second matters even
though it passes on `main`.

Checked by hand: nothing. There is no HTTP surface — the pass is scheduled —
so no `backend/tool/smoke_test.py` check was added, per the plan's boundary.

## Documentation

Updated: ADR-0013, ADR-0025, `backend/doc/architecture/tombstone-collection.md`,
`backend/doc/slices/sync/meta.yml`, `doc/architecture/deletion.md`.

Deliberately left alone:

- **`backend/doc/architecture/authentication.md` and ADR-0003's ninety-day
  ceiling.** Both claim 90 days bounds how long a tombstone can survive.
  Neither held for an account that ran out of devices; both do now. Checked,
  read as true, not edited — the ADR-0013 revision entry says so, so nobody
  has to re-derive it.
- **ADR-0013's `rationale` and `alternatives`.** Every claim in both was
  audited against the new behaviour and none of them moved: `r1`–`r3` are
  about convergence, the retention clock and the blanked row, and `r4` is a
  preference claim about the client's rejoin, owned by the maintainer and
  behind an escalation `doc/adr/00-RULES.md` requires. "A tombstone that is
  never collected" stays a rejected alternative, and its `rejected_because`
  needs no edit — this closes the last case where it was still in force,
  which is the rejection being enforced rather than revisited.
- **ADR-0013's dated revision entries.** The 2026-08-03 entry says collection
  "runs at the pace people open the app on their least-used device", which is
  still true of an account that has devices and was never a claim about one
  that has none — it names the inactivity sign-out as the bound itself. A
  dated entry records what was thought then; the 2026-08-19 entry supersedes
  it rather than rewriting it.
- **`DeviceCursorReconciler`.** The seeding stall is now written down and
  reproduced in a test, but not fixed; fixing it means changing the batching.
- **`SnapshotsRepository.purgeDeliveredTombstones`.** Its doc says
  `minPulledSeq` "is the lowest cursor across the account's devices", which
  stays true under the reading this task installs — the caller's constant is
  where the +infinity argument belongs.

## Follow-up

- **The seeding stall is real and unfixed.** A full page of devices sharing
  one enrolment instant leaves the tail without cursors on every pass. It is
  now a trap in `tombstone-collection.md` and a passing test, and it is why
  the fail-safe is kept — but the batching is still wrong. A separate finding,
  named out of scope by this task's plan.
- **One failure mode is genuinely no longer covered.** If `auth_devices` rows
  were *lost* rather than unreachable, the sweep and `hasDevices` would agree
  the account is deviceless and the tombstones would go. Accepted during
  preparation: both questions read the same table and no cheaper second source
  exists. Recorded in the ADR-0013 revision entry.
- **Account reaping is still not built.** A deviceless account keeps its live
  snapshots indefinitely, which is what `doc/recovery.md` promises. Only
  tombstones are dropped here; ADR-0025 says where reaping would live.
