# Collect tombstones for an account with no devices

# Abstract

An abandoned account pins its tombstones forever

# Context

`SyncService.collectTombstones` reads the account's lowest cursor and gives
up when there is none: `deviceCursors.lowestCursor(accountId) ?: return 0`.
That early return is deliberate and documented as the fail-safe -- a lookup
that goes wrong should collect *less*, never more -- but it also answers the
case where the account genuinely has no device left, which is the state
`DeviceService.signOutInactive` produces after 90 days of silence, once
sync's orphan sweep drops the cursors behind it.

So the sign-out inverts its own purpose. It exists to stop a phone in a
drawer pinning tombstones forever; signing that phone out makes them
permanent instead, because nothing is left to advance the minimum. The
account keeps a row per deletion it ever made -- the "tombstone that is
never collected" ADR-0013 lists as a rejected alternative.

Two pages claim the opposite today. ADR-0003 says ninety days "is therefore
also the ceiling on how long a deleted note's tombstone can survive", and
`backend/doc/architecture/authentication.md` repeats it. Neither holds for
an account whose last device went.

The state is not exotic: `doc/recovery.md`'s "I lost my phone and it was my
only device" is exactly it, and the account is meant to be recoverable from
there.

**What makes collecting safe** is already built and is not this task's
work. Every device that can arrive at a deviceless account is covered:
`AuthService._reconcileLocalData` gives a device whose database is bound to
nobody a first enrolment with nothing to reconcile, and one bound to *this*
account a rejoin -- it forgets its pull position, re-reads the log from the
start, and `RejoinReconciler` finds deletions by absence rather than by
tombstone (ADR-0003 and ADR-0013, both revised 2026-08-12). The client
already assumes tombstones may be collected while it is away.

> **T009 moved everything the original finding named**, and its
> `50-result.md` records what changed. The question survived the move; the
> Context above is written against the code as it stands after it.

# Goal

Treat an empty cursor set as everything delivered and collect -- but only
where `auth/` confirms the account holds no device, so that the
collect-less fail-safe still covers the case where sync's own cursor table
is merely wrong.

# Acceptance Criteria

- An account whose last device was signed out has its tombstones collected
  by the next `SyncMaintenance.run()`, shown by a device that re-enrols
  afterwards and pulls the account from `0` seeing no tombstone.
- An account that still holds a device in `auth/` collects nothing while
  its cursor set is empty, shown by a device whose cursor row is missing
  and which the seeding step cannot reach.
- Both are covered in `TombstoneCollectionTest`, driven through
  `SyncMaintenance.run()` rather than by calling the collector directly.
- ADR-0013 records the empty-set reading, why it is safe, and that it is
  confirmed with `auth/` rather than inferred from an absence.
- ADR-0025's port table names the third question `sync/` asks `auth/`.
- `backend/doc/architecture/tombstone-collection.md` no longer says "no
  cursors at all means collect nothing", and `doc/architecture/deletion.md`
  says what an empty device set means.
- No frontend change, no schema change, no new endpoint.

# Evidence

- architecture-and-drift-review.md E4
- `SyncService.collectTombstones` -- the `?: return 0` this task is about.
- `SyncMaintenance.run` -- seed, sweep, then collect;
  `DeviceCursorReconciler` and `TombstoneCollector` are the two halves.
- `backend/doc/architecture/tombstone-collection.md` -- "No cursors at all
  means collect nothing", the claim this task revises.
- `backend/doc/architecture/authentication.md` and ADR-0003 -- the ninety-day
  ceiling that is not one today.
