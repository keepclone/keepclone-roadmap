# Execution Log

## 2026-08-07 -- start

Status `ready` -> `in-progress`. Working the plan's three stages in order,
keeping the suite green at the end of each.

Read before touching anything: `00-meta.yml`, `10-description.md`,
`20-prompt.md`, `30-plan.md`, `doc/adr/README.md`, ADR-0022,
`backend/CLAUDE.md`, `backend/doc/architecture.md`, every Kotlin source and
test under `backend/src`, `V1__init.sql`, `application.yml`,
`frontend/lib/auth/data/auth_api_client.dart`, `backend/tool/smoke_test.py`.

Confirmed the cycle the task describes is still exactly as written:
`auth/AuthService.kt:3-8` imports five types from `account/` and `device/`,
`account/AccountKeyService.kt:3` imports `auth.OpaqueSecrets`.

## Stage 1 -- the boundary

ADR-0025 written first (`doc/adr/0025-backend-slices-own-their-tables.md`),
recording the slicing rule and its two consequences. It refines ADR-0022,
which had said this was "not the backend's problem" -- true about wiring,
wrong about ownership, so ADR-0022 gets a pointer rather than a supersede.

Moved with `git mv` so the history follows the code: `AccountKey*` from
`account/` and the whole of `device/` into `auth/`, `AuthenticatedDevice` and
`DeviceTokenAuthFilter` out of `config/` into `auth/`, `AuthProperties.kt`
into `account/RegistrationProperties.kt`. `device/` is gone.

Renames, because the old names stopped being true:

- `AuthService` -> `EnrolmentService`, `AuthController` ->
  `EnrolmentController`. "Auth" now names the whole slice -- credentials,
  the filter, key and device management -- so a class called `AuthService`
  that only enrols would be the misleading part.
- `AuthExceptions.kt` is gone. `InvalidApiKeyException` sits in
  `EnrolmentService.kt` and `RegistrationClosedException` in
  `RegistrationService.kt`, following `KeyMaterialMissingException`, which
  already lived beside the service that throws it.

Three decisions taken during the move that the plan left open:

- **The registration gate stays on the controller**, not in
  `RegistrationService`. `RegistrationProperties.open` is documented as
  "whether an *unauthenticated caller* may create an account" -- it gates the
  HTTP edge, not account creation. Putting it in the service would also break
  out-of-band provisioning on a closed server, which
  `ClosedRegistrationApiTest` covers deliberately.
- **The ports are concrete classes, not interfaces.** `RegistrationPolicy`
  has one method over `RegistrationProperties`; a second file declaring an
  interface for a single implementation would be the "extra abstraction
  layer" `backend/CLAUDE.md` rules out. What the plan asked for is a *named*
  dependency stating one question, and a narrow class is that.
- **No `mintFirstKey` wrapper.** The plan's port table names the
  `account -> auth` edge `mintFirstKey(accountId)`;
  `AccountKeyService.mint(accountId)` already *is* that call, and a wrapper
  would only rename it. ADR-0025's table records the real name.

Test edits: imports only, plus `ClosedRegistrationApiTest` autowiring
`RegistrationService.register()` where it used to call
`AuthService.createAccount()` -- forced by the method changing slices, not by
behaviour. Test files stay in their existing packages.

`./gradlew test` green. Import direction verified by grepping every
`import com.keepclone` per package: `auth/` imports no other slice,
`account -> auth`, `server -> account`, `config -> account, auth`,
`sync -> account, auth`. The cycle is gone; `sync -> account` is
`SyncMaintenance.accounts.findAll()`, which stage 3 removes.

## Stage 2 -- the routes

`/account/keys` -> `/auth/keys`, `/devices` -> `/auth/devices`, in the two
controllers, `ApiTestClient`, `frontend/lib/auth/data/auth_api_client.dart`
and `tool/smoke_test.py`. `SecurityConfig` needed no change: its matchers are
already exact and per-method, which is what makes the rename safe.

`AccountManagementApiTest` moved to `auth/CredentialManagementApiTest` -- it
drives keys and devices, both of which are now `auth/`'s.

Its `managing devices requires a token` test was replaced rather than
retargeted: it posted to the *keys* route under a name about devices, and
asserted nothing about the hazard the rename introduces. The two tests that
replace it are named for that hazard -- `/auth/enrol` is anonymous, so a
later `/auth/**` permitAll would leave every other assertion in the file
passing while handing an anonymous caller the account's credentials. Two
matching checks added to `tool/smoke_test.py`.

`ApiTestClient.getJson` now takes a nullable token and omits the header when
it is null, so "anonymous" is tested as *no header* rather than as a token
the filter fails to resolve. Those are different code paths.

`./gradlew test` green. No frontend test or tool references either route.

## Stage 3 -- sync's cursor

`V2__sync_owns_its_cursors.sql`: `sync_device_cursors`, a backfill from
`devices.last_pulled_seq`, the column dropped, `sync_maintenance` for the
watermark, and three indexes -- `(account_id, last_pulled_seq)` for the
per-account minimum, `devices(created_at)` for the delta, and a partial
`snapshots(account_id) where deleted` for the candidate scan. V1 untouched.

Shape of the code:

- `sync/SyncCursorStore` (JdbcClient): the upsert `pull` writes, the
  `on conflict do nothing` seed, the keyset page, the watermark.
- `auth/DeviceDirectory`: `existing(ids)` and `enrolledSince(instant, limit)`,
  plus `EnrolledDevice`. Nothing else about devices leaves the slice.
- `sync/DeviceCursorReconciler`: the two passes.
- `sync/TombstoneCollector`: candidate accounts from the log, collect per
  account.
- `sync/SyncMaintenance`: schedule and logging only. `accounts.findAll()` and
  the `AccountRepository` dependency are gone -- `sync/` now imports nothing
  but `auth/`.
- `auth/InactiveDeviceSignOut`: its own cron at 03:30, half an hour before
  sync's 04:00.

Decisions taken here:

- **No `@Transactional` on the maintenance passes.** Every batch is a single
  statement, so each is already atomic, and annotating the loops would have
  made a sweep of the whole table one long transaction -- the opposite of
  what batching is for. `collectTombstones` stays transactional because it
  takes the advisory lock and then purges, which must share one.
- **`account_id` does keep a cascading FK**, mirroring `snapshots`. The
  rejected FK was the one to `devices`, which would have put sync's cleanup
  behaviour in a migration auth's code never looks at. This one is sync's own
  table following sync's own convention, and nothing relies on it for a
  revoked device.
- **The liveness write lives in `DeviceService.authenticate`, not in the
  filter.** The plan says the filter writes `last_seen_at`; what the criterion
  is after is that liveness follows authentication rather than sync, and it
  does. Keeping the write in a service means the filter is only header
  parsing and can be reasoned about without a servlet.
- **A tie guard on the seeding loop.** Resuming by `created_at` cannot make
  progress if a full page shares one instant, so that case logs and leaves the
  watermark alone rather than looping forever or skipping the tail.
- **pgjdbc will not read a `timestamptz` as an `Instant`** through raw JDBC
  (Hibernate hides this). `SyncCursorStore` goes through `OffsetDateTime` both
  ways; recorded in the architecture doc's "things that bit us".

Tests: `TombstoneCollectionTest` now drives `SyncMaintenance.run()` rather
than `collectTombstones` directly, because reconcile-then-collect is the
contract and the last step alone is not what any caller does. It asserts on
whether a tombstone still reaches a device pulling from zero, rather than on
a returned count, which would depend on what other tests left in the shared
database. Two sibling-device tests added -- the device seeded by the sweep and
the device that had pulled before the purge. New
`DeviceCursorReconciliationTest` covers the empty-page seed, idempotent
seeding, the orphan sweep, and that a replayed old cursor cannot rewind. It
reads `sync_device_cursors` through `JdbcClient` because there is no HTTP
surface for it and inventing one to make a test comfortable is the wrong
trade.

## Validation

- `./gradlew test --rerun-tasks`: 84 tests, 0 failed, 0 skipped.
- `python3 tool/smoke_test.py`: 52/52.
- `fvm flutter analyze lib/auth`: clean. `fvm flutter test test/auth`: 62
  passed.
- Import graph re-checked: `auth ->` nothing, `account -> auth`,
  `server -> account`, `sync -> auth`, `config -> account, auth`.

The smoke test ran against a throwaway compose project
(`docker compose -p keepclone-smoke`, port 8099), removed afterwards. The
default `keepclone` stack could not start: its persisted volume holds a
`V1__init.sql` applied on 2026-08-02 whose checksum no longer matches the file
in the repo, which predates this task. That volume was left alone rather than
dropped -- it is the user's, and it is theirs to discard.

## Documentation

ADR-0025 written. ADR-0022 gained the pointer. ADR-0003, ADR-0013 and
ADR-0019 each carried a claim this change falsifies, so each got a revision
entry naming ADR-0025, a revised date, and an index status. ADR-0019 had no
Revisions section; it has one now, matching the house pattern.
`backend/CLAUDE.md` and `backend/doc/architecture.md` updated. The root
`doc/architecture.md` and `doc/security.md` were checked and remain true as
written.

## Amendment -- one migration, not two

At the user's instruction, `V2__sync_owns_its_cursors.sql` is deleted and its
whole content folded into `V1__init.sql`: `devices` never has
`last_pulled_seq` in the first place, and `sync_device_cursors`,
`sync_maintenance` and the three indexes are declared there. The backfill and
the `drop column` disappear with it -- there is nothing to migrate from.

This knowingly breaks "migrations are immutable once merged". The rule
protects deployed data, there is none, and V1 had already been folded once
for the same reason. Recording it because the next person reading the rule
should find the exception argued rather than discover it in a diff:
`backend/doc/architecture.md` now says both folds were deliberate and that
the rule binds from the first deployment onward.

Consequence for anyone holding an older database: V1's checksum changed, so
Flyway refuses to start against a volume that applied the previous one. The
answer while nothing is deployed is to drop the volume, not to repair the
history.

Re-validated end to end: `./gradlew test --rerun-tasks` 84 passed, 0 failed;
`docker compose up --build -d` then `python3 tool/smoke_test.py` 52/52 against
a fresh volume, with `flyway_schema_history` holding exactly one row and all
eight tables present.

`doc/adr/0025-backend-slices-own-their-tables.md` "To change" reworded --
reversing this means amending V1 again, not reverting a numbered step.

## Amendment -- note left in U003

U003's premise survives T009 but every name and line number in it does not,
so its Context gained a block quote pointing at this task's `50-result.md`
and listing what moved: the state is "no cursor rows" rather than "no device
rows"; `signOutInactiveDevices` is `DeviceService.signOutInactive` on auth's
own schedule and no longer runs first in the same job; the early return is
`cursors.lowestCursor(accountId) ?: return 0` and is now deliberate and
documented as the collect-less fail-safe -- which is the thing U003 still has
to decide is right. Its three Evidence line numbers were replaced with the
class and method names, since the numbers no longer resolve.

Its `00-meta.yml` is untouched: the task is not this one's to re-scope.
