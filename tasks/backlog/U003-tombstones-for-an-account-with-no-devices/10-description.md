# Collect tombstones for an account with no devices

# Abstract

An abandoned account pins its tombstones forever

# Context

collectTombstones returns 0 when the account has no device rows, which is
exactly the state signOutInactiveDevices produces - and it runs first in the
same job. So the account whose last device was signed out keeps every
tombstone permanently, inverting the intent that a device which never
returns should not pin them.

> **T009 moved everything this names.** The question is unchanged and still
> open; the code it points at is not. Read `T009`'s `50-result.md` before
> picking this up. What changed:
>
> - The state is now "no rows in `sync_device_cursors` for the account",
>   not "no device rows". Sync keeps its own cursor table and never reads
>   `devices` (ADR-0025).
> - `signOutInactiveDevices` is `DeviceService.signOutInactive`, owned by
>   `auth/` and scheduled by `InactiveDeviceSignOut` on its own cron. It no
>   longer runs first in the same job, so "runs first" is no longer part of
>   the setup - though the state it produces still is, once sync's orphan
>   sweep drops the cursors behind it.
> - The early return lives in `SyncService.collectTombstones` as
>   `cursors.lowestCursor(accountId) ?: return 0`, and it is now deliberate
>   and documented as the fail-safe: a lookup that goes wrong should collect
>   *less*, never more. Whether that is the right answer for a genuinely
>   deviceless account is exactly what this task still has to settle.
> - The three Evidence line numbers below no longer resolve.

# Goal

Treat no devices as everything delivered and collect, or leave it and record
the case in ADR-0013 so nobody re-derives it.

# Acceptance Criteria

- Either an account with no device rows collects its tombstones, or ADR-0013
  records why it deliberately does not.
- The interaction with signOutInactiveDevices, which runs first in the same
  job and produces exactly this state, is stated.

# Evidence

- architecture-and-drift-review.md E4
- `SyncService.kt`, `SyncMaintenance.kt` -- line references dropped, they
  pointed at pre-T009 code. The early return is now
  `SyncService.collectTombstones`; the pass is `SyncMaintenance.run` calling
  `DeviceCursorReconciler` and then `TombstoneCollector`.
