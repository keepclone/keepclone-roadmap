# Analysis

The original task (split `auth/dto/AuthDtos.kt` three ways) was a symptom
fix. Executing it surfaced the cause: the packages are cut on two axes, so
`auth/` has to reach into `account/` and `device/` for data it uses but does
not own, and `account/` reaches back for `OpaqueSecrets`. The DTO split is
absorbed here -- wire types land with the slice that owns them, once the
slices are right.

The target boundary, argued and settled with the user:

```text
config/    security chain, error mapping -- composition, no wire contract
server/    GET /server/info, aggregating what each domain publishes
account/   Account, registration, key material
auth/      OpaqueSecrets, AccountKey, Device, enrolment, token filter
sync/      the change log, and its own device cursors
```

Remaining cross-slice edges, all one-directional and all named:

| Edge | Port |
| --- | --- |
| server -> account | `RegistrationPolicy.isOpen()` |
| account -> auth | `mintFirstKey(accountId)` |
| sync -> auth | `DeviceDirectory.existing(deviceIds): Set<UUID>` |
| sync -> auth | `DeviceDirectory.enrolledSince(instant, limit)` |

Every edge is a call, in one direction, from the slice that needs something
to the slice that has it. `auth/` names no other slice and publishes no
event; nothing points back into `sync/`.

## Why the GC is shaped the way it is

An earlier draft had sync call `allAccountIds()` and then
`deviceIdsFor(accountIds)`. Both load everything, and the second
materialises a cross-product; the user rejected the shape, correctly. The
replacement removes the enumeration rather than paginating it:

- **Collection is driven from the change log.** Only accounts holding
  tombstones can yield anything, and that set comes from sync's own table by
  keyset scan. `accounts.findAll()` is deleted, not replaced.
- **The device port asks, it does not enumerate.** The orphan sweep pages
  over sync's cursor table and asks `existing(batch)` per page: memory is
  O(batch), the pass is resumable, and auth never hands out a list.
- **Seeding is a delta query, not an event.** `enrolledSince(instant,
  limit)` returns what enrolled since the last sweep, so sync's correctness
  does not depend on auth remembering to announce anything -- the same
  reasoning that rules out `DeviceRevoked`, applied to the other direction.
  One mechanism covers both halves, and `auth/` stays unaware that `sync/`
  exists.

`created_at` is the column to query, not an `updated_at`: re-enrolment from
a known device mutates the existing row without changing `created_at`, and
that device already has a cursor. It needs an index.

## Why the watermark is not load-bearing

The pull path seeds its own cursor row -- including on a first pull whose
page comes back empty, which is the case an implementation is most likely
to skip. So in the ordinary case a cursor exists seconds after enrolment,
and `enrolledSince` is a backstop for the device that enrolled and then went
quiet.

That makes the stored `lastSweptAt` an optimization rather than a
correctness mechanism: seeding is `insert ... on conflict do nothing`, so a
stale, overlapping or reset watermark costs a wasted query and nothing else.
Overlap the window by a safety margin regardless. `created_at` is stamped
when the entity is constructed rather than when it commits, so a row can
commit *after* a pass that recorded a later watermark, and an exact `>`
would miss it permanently.

Two properties to preserve while doing it: `min(last_pulled_seq)` becomes an
indexed aggregate on sync's own table rather than loading every device
entity to read one column, and `if (cursors.isEmpty()) return 0` stays --
with cursor set equal to device set it means "no devices" exactly as today,
and it is the fail-safe that makes a bad lookup collect *less* rather than
more.

If the candidate scan ever becomes the bottleneck, the next move is a
dirty-set of accounts touched by a purge. Do not build it now.

## Decisions deliberately not left open

- **Nothing is merged.** `account/` and `auth/` both survive; only the line
  between them moves.
- **No FK, no `orphanRemoval`.** A cascade puts one domain's behaviour in
  another domain's migration, invisible to every stack trace and every test
  that does not hit Postgres. `orphanRemoval` is worse: it would require
  `Device` to hold an association to sync's entity, inverting the dependency
  the whole task exists to fix.
- **No cross-domain events, in either direction.** An orphan or missing
  cursor costs tombstone retention and nothing else, so this is convergent
  state rather than an invariant -- a sweep that self-heals beats a
  notification that only fires where someone remembered to publish it.
  Account deletion, when it comes, is the opposite case and should get the
  event bus; do not pre-build it here.
- **Two methods on `DeviceDirectory`, not one fused call.** A merged
  `existsOrNewSince(ids, threshold)` was considered and rejected: membership
  takes a set and is called once per page of the cursor sweep, while the
  delta takes an instant, returns an unbounded list needing its own paging,
  and runs once per pass. Fusing them forces either a repeated delta or
  semantics that depend on which batch is in flight.
- **Seeding is not dropped, though it looks droppable.** The argument for
  dropping it is that a device with no cursor has never pulled, so it holds
  nothing and needs no tombstone. That breaks for a device that *pushes*
  without ever pulling: it holds records it created, and if a sibling purges
  one and the tombstone is collected before that device's first pull, it
  pulls from 0, receives the live set, and keeps a local copy of something
  deleted elsewhere. Whether that converges depends on whether the client
  treats a from-0 pull as a bootstrap that replaces local state -- unverified
  client behaviour. Keeping today's semantics costs one delta query and
  removes the need to be right about it.
- **No URL beyond the two renames.** `/server/info`, `POST /accounts`,
  `/auth/enrol`, `/account/key-material` and `/sync/*` keep their paths and
  shapes.

# Implementation Strategy

Three stages, each independently shippable and green. The task is large; if
it needs splitting, split it here.

**Stage 1 -- the boundary.** No wire change, no schema change. Write the ADR
first, then move code. The suite must go green with no test edits beyond
imports, which is the evidence that nothing behavioural moved.

**Stage 2 -- the routes.** `/auth/keys` and `/auth/devices`, plus the client
and the smoke test, plus the anonymous-401 tests.

**Stage 3 -- sync's cursor.** Migration, `DeviceDirectory`, the GC, and the
liveness and sign-out moves. This is the only stage that can change
behaviour, so it carries the sibling-device test.

# Files to Modify

Stage 1:

- new `doc/adr/00NN-backend-slices-own-their-tables.md`; pointer added to
  `doc/adr/0022-features-are-modules.md` and a row in `doc/adr/README.md`
- new `server/` slice; `ServerInfoResponse` moves there
- `account/`: `Account`, `AccountRepository`, `KeyMaterial*`,
  `RegistrationProperties` and a new registration service/controller taking
  `POST /accounts` from `AuthController`
- `auth/`: gains `AccountKey*`, `Device*`, `DeviceTokenAuthFilter`,
  `AuthenticatedDevice`; `AuthService` becomes enrolment only
- `device/` is removed
- `config/`: `SecurityConfig` matchers, `ApiExceptionHandler` imports
- `backend/CLAUDE.md`, `backend/doc/architecture.md` ("Layers", "The API")

Stage 2:

- `config/SecurityConfig.kt`, the two controllers, their tests
- `frontend/lib/auth/data/auth_api_client.dart`
- `backend/tool/smoke_test.py`
- `backend/doc/architecture.md` endpoint table

Stage 3:

- `db/migration/V<n>__sync_device_cursors.sql`: the cursor table, the
  sweep's watermark, an index on `devices(created_at)`, and dropping
  `devices.last_pulled_seq`
- `sync/`: cursor entity/store, `SyncService`, `SyncMaintenance`
- `auth/`: `DeviceDirectory`, inactivity sign-out and its properties,
  `last_seen_at` write in the filter
- `backend/doc/architecture.md` persistence table and load-bearing details

# Task Checklist

- [x] Argue and write the slicing ADR; update `doc/adr/README.md` and add
      the pointer in ADR-0022
- [x] Create `server/` and move server discovery out of auth, with
      `RegistrationPolicy` as the port
- [x] Move registration into `account/`; `auth/` stops touching `accounts`
- [x] Move `AccountKey*` and `Device*` into `auth/`; delete `device/`
- [x] Move `DeviceTokenAuthFilter` and `AuthenticatedDevice` into `auth/`
- [x] Land the DTOs with their slices (the original T009 scope)
- [x] Confirm the cycle is gone and the suite is green with import-only test
      edits
- [x] Rename to `/auth/keys` and `/auth/devices`; update the Flutter client
      and the smoke test
- [x] Add anonymous-401 tests for both renamed routes
- [x] Add the cursor table and migrate `last_pulled_seq` off `devices`
- [x] Seed the cursor on first pull, including when the page is empty
- [x] Add `DeviceDirectory` and seed stragglers from `enrolledSince`, with
      an overlapping window over the stored watermark
- [x] Move `last_seen_at` to the token filter, keeping the throttle
- [x] Move inactivity sign-out to `auth/` with its configuration
- [x] Replace `accounts.findAll()` with change-log-driven candidates and the
      batched orphan sweep over `existing(batch)`
- [x] Sibling-device test: device enrolled before a purge converges on its
      first pull, both when it has pulled since enrolling and when the
      sweep is what seeded it
- [x] `./gradlew test` and `python3 tool/smoke_test.py`

# Risks

- **`/auth/*` becomes a mixed-authentication prefix.** `/auth/enrol` is
  anonymous while `/auth/keys` and `/auth/devices` are not. Today's chain
  uses exact matchers, so it is safe; a later wildcard permitAll would
  silently expose credential management. The 401 tests exist for this and
  should say so in their names.
- **Dropping `devices.last_pulled_seq` is destructive.** There is no
  deployed instance, but the convention is that merged migrations are
  immutable -- so add a new `V<n>` rather than editing `V1__init.sql`.
  Flagged because the repo folded an earlier V1/V2 for readability and
  someone may reasonably want that again; the recommendation is to follow
  the stated rule.
- **Behaviour hiding in a refactor.** Stage 3 changes who writes
  `last_seen_at` and who deletes devices. The ordering guarantee in
  `SyncMaintenance`'s KDoc ("the two halves belong together and run in that
  order") stops holding once sign-out moves to auth, and stops mattering,
  because a late sign-out only costs one more pass. Rewrite that comment
  rather than leave a guarantee the code no longer makes.
- **Scope.** This is three changes wearing one id. The stage boundaries
  above are the split lines if it needs to become three tasks; its position
  in the v1 order was set when it was a DTO move and should be revisited.
