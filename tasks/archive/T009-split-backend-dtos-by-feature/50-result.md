# Commit

```text
refactor(backend): give every slice its own tables and one way in
```

# Summary

`auth/` was a capability package standing next to two packages named after
tables, so it had nowhere to keep its own data and reached into theirs --
and `account/` reached back for `OpaqueSecrets`. That cycle was the
mechanical consequence of the mixed axis, and three other oddities shared its
root: sync writing device rows, the token filter stranded in the composition
root, and server discovery served by the auth controller.

The packages are now cut on one axis. `account/` owns the account and its
opaque documents; `auth/` owns credentials in both forms, which is the first
time ADR-0019's "keys and tokens are one kind of object" has had a
structural home; a thin `server/` owns discovery; `sync/` owns the cursor it
used to keep in someone else's table. `auth/` imports no other slice, and
every remaining cross-slice edge is a call in one direction to a class that
publishes exactly one question.

The original scope -- splitting `auth/dto/AuthDtos.kt` three ways -- is
absorbed: each wire type landed with the slice that owns it, once the slices
were right.

# Changes

**Slices.** `device/` is gone; `server/` is new. `AccountKey*` moved
`account/` -> `auth/`, all of `device/` -> `auth/`, `AuthenticatedDevice` and
`DeviceTokenAuthFilter` `config/` -> `auth/`, `AuthProperties` -> `account/`.
`AuthService`/`AuthController` became `EnrolmentService`/`EnrolmentController`
now that "auth" names the whole slice. Registration is `account/`'s, with the
open/closed gate on the controller because the flag is about who may ask over
HTTP, not about whether an account can exist.

**Ports.** `RegistrationPolicy.isOpen()` (server -> account),
`AccountKeyService.mint()` (account -> auth), and
`DeviceDirectory.existing(ids)` / `enrolledSince(instant, limit)`
(sync -> auth). Concrete narrow classes rather than interfaces, per
`backend/CLAUDE.md` on abstraction layers.

**Routes.** `/account/keys` -> `/auth/keys`, `/devices` -> `/auth/devices`,
with the Flutter client and `tool/smoke_test.py` updated. `SecurityConfig`
needed no change -- its matchers are already exact, which is what makes the
rename safe and is now asserted rather than assumed.

**Cursors.** `V1__init.sql` was amended in place rather than migrated
forward: `devices` never has `last_pulled_seq`, and `sync_device_cursors`,
`sync_maintenance` and three supporting indexes are declared there. Nothing
is deployed and there is no data anywhere, so a schema that reads as a design
beats one that reads as a history of how it was arrived at — the same call
that folded an earlier V1/V2. **The immutability rule is not relaxed**; it
binds from the first deployment onward, and `backend/doc/architecture.md`
says so. Anyone holding a database from before this must drop the volume,
because V1's checksum changed. `pull` seeds a
device's row on its first call, including when the page comes back empty. The
maintenance pass seeds stragglers from a `created_at` delta over a stored
watermark, sweeps orphans by paging its own table and asking `existing(page)`,
then collects -- with candidate accounts read out of the change log, so
`accounts.findAll()` is deleted rather than replaced and `sync/` no longer
imports `account/` at all. No FK to `devices`, no `orphanRemoval`, no
cross-domain event; the reasoning for each is in ADR-0025.

**Liveness and sign-out.** `last_seen_at` is written when a request
authenticates rather than when it syncs, still throttled. Signing out inactive
devices is `auth/`'s, on its own schedule half an hour before sync's pass; the
ordering guarantee `SyncMaintenance` used to make is gone and documented as no
longer mattering.

# Tests

- `./gradlew test --rerun-tasks` -- **84 passed, 0 failed, 0 skipped.**
- `python3 tool/smoke_test.py` -- **52/52**, including two new checks that
  `/auth/keys` and `/auth/devices` refuse an anonymous caller.
- `fvm flutter analyze lib/auth` clean; `fvm flutter test test/auth` 62
  passed.

New coverage: two sibling-device tests (a device seeded by the sweep, and one
that had pulled before the purge, both learning of it on their next pull);
`DeviceCursorReconciliationTest` for the empty-page seed, idempotent seeding,
the orphan sweep, and a replayed old cursor failing to rewind; and two
anonymous-401 tests named for the hazard the rename introduces rather than for
the assertion they make.

`TombstoneCollectionTest` now drives `SyncMaintenance.run()`. Calling
`collectTombstones` alone tests something no caller does: reconciling the
cursor set is part of the contract, not a preamble to it.

The smoke test ran against the default `docker compose` stack on a fresh
volume, with `flyway_schema_history` holding exactly one row and all eight
tables present. **That stack is still running** and is configured
`restart: unless-stopped`; `docker compose down -v` in `backend/` if it is
not wanted.

# Documentation

- **ADR-0025** (new) records the slicing rule and its two consequences, with
  the FK, `orphanRemoval` and event options written up as rejected rather than
  omitted.
- **ADR-0022** gains the pointer: its "not the backend's problem" holds for
  wiring, not for ownership.
- **ADR-0003, ADR-0013, ADR-0019** each carried a claim this change falsifies
  -- the cursor's address, how collection finds its work, the device row being
  load-bearing. Each got a revision entry naming ADR-0025, a revised date, and
  an index status. ADR-0019 had no Revisions section and now does.
- `backend/CLAUDE.md`: the package list, the ownership and reconcile-don't-
  notify rules, and the JPA/JdbcClient split.
- `backend/doc/architecture.md`: Layers became Slices with the port table, the
  persistence table gained an owner column and the two new tables, a
  "Tombstone collection" section describes the three-step pass and its three
  traps, the endpoint table and the `/auth` mixed-prefix hazard, and the
  pgjdbc `timestamptz`/`Instant` trap joined "things that bit us".
- Root `doc/architecture.md` and `doc/security.md` checked; both remain true.

# Follow-up

- **U003's question survives; its code references did not.** Its Context now
  carries a note pointing back here and listing what moved -- the state is "no
  cursor rows", the sign-out is `DeviceService.signOutInactive` on auth's own
  schedule and no longer runs first in the same job, and the early return is
  `cursors.lowestCursor(accountId) ?: return 0`, which is now deliberate and
  documented as the collect-less fail-safe. Whether that is the right answer
  for a genuinely deviceless account is exactly what U003 still has to settle.
  Its `00-meta.yml` is untouched: re-scoping it is not this task's business.
- **T009's position in the v1 order (8 of 34) was set when it was an ease-8
  DTO move** and is worth revisiting now that it is done, for what it unblocks
  rather than for itself.
- **The directory slug still reads `T009-split-backend-dtos-by-feature`.** The
  schema says slugs should stay stable, so it was left alone; the honest name
  is the title.
- **Nothing tunes the maintenance pass in `application.yml`.**
  `keepclone.sync.maintenance-batch-size`, `keepclone.sync.seed-window-overlap`
  and `keepclone.device.sign-out-cron` exist with defaults in code but are not
  written out with the others. Worth adding when the file is next touched, for
  discoverability rather than because anything needs changing.
  *Done since, on 2026-08-07: all three are in `application.yml`, and the
  device properties moved from `keepclone.device` to `keepclone.auth.device`
  to match the slice they belong to.*
