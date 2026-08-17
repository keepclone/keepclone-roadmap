# Re-cut the backend account, auth and sync domain boundaries

# Abstract

auth and account form a package cycle, and sync writes device rows it does
not own

# Context

The backend packages are cut on two axes at once. `account/` and `device/`
are named after tables; `auth/` is named after a capability and owns no
table at all -- it is use-cases over other packages' entities. A capability
package standing next to entity packages has nowhere to put its data
access, so it reaches into theirs, and the reach goes both ways:

- `auth/AuthService` uses `account.Account`, `AccountRepository`,
  `AccountKeyRepository`, `AccountKeyService`, `device.Device` and
  `DeviceRepository`, writing three tables it does not own.
- `account/AccountKeyService` uses `auth.OpaqueSecrets`.

That is a package cycle, and it is the mechanical consequence of the mixed
axis rather than an accident anyone can tidy away locally.

Three more symptoms share the root:

- `sync/SyncService` writes device rows directly -- `lastPulledSeq`,
  `lastSeenAt`, and `devices.deleteAll(stale)`. Sync revokes credentials
  belonging to another domain, through the entity, with no contract in
  between.
- `DeviceTokenAuthFilter`, the authentication mechanism itself, sits in
  `config/` -- the composition root -- and reaches into two feature
  packages.
- `GET /server/info` is served by the auth controller although it is not an
  auth feature. It fuses two things: whether this is a keepclone server, and
  whether registration is open.

Two facts frame the fix. `OpaqueSecrets` states that API keys and device
tokens "are one concept deliberately" (ADR-0019, ADR-0003), yet the issuer,
`AccountKey` and `Device` live in three different packages -- the design's
central claim has no structural home. And the Flutter client already keeps
all of this in a single `lib/auth/` feature, so "one concept keeps one name
across layers" is broken across the wire as well.

The line between the two domains is currently noun-versus-verb. The real
line is *the account and what it holds* against *what may reach it*.

# Goal

Move the boundary rather than merge the domains: `account/` owns the account
and its opaque documents, `auth/` owns credentials in both forms and the act
of proving them, a thin `server/` slice owns server discovery, and `sync/`
owns its own cursor state instead of borrowing a column. Each slice owns its
tables and is reached only through a named port; the URL space mirrors the
slices.

# Acceptance Criteria

- No package cycle. `auth/` imports nothing from `account/`; `account/`
  imports `auth/` only to mint an account's first key. Sync reaches auth
  only through named ports.
- `account/` owns `Account`, registration (including
  `RegistrationProperties`) and key material. `auth/` owns `OpaqueSecrets`,
  `AccountKey`, `Device`, enrolment, `DeviceTokenAuthFilter` and
  `AuthenticatedDevice`. `device/` no longer exists as a top-level package.
  `config/` keeps the security chain and error mapping and gains no wire
  contract.
- A `server/` slice serves `GET /server/info` by aggregating what each
  domain publishes; `account/` exposes registration openness through a
  policy port. The response shape is unchanged and it stays one round trip.
- Routes become `/auth/keys` and `/auth/devices`; `frontend`'s
  `auth_api_client.dart` and `tool/smoke_test.py` are updated with them.
  Anonymous access to both returns 401, asserted by a test, and the security
  chain keeps per-endpoint matchers rather than an `/auth/**` rule.
- Sync owns a cursor table keyed on the device row id and carrying
  `account_id`; `devices.last_pulled_seq` is gone and sync never reads or
  writes the devices table.
- `last_seen_at` is written by `DeviceTokenAuthFilter`, throttled by the
  existing refresh interval, so liveness reflects any authenticated request
  rather than only sync traffic.
- Signing out inactive devices is owned by `auth/`, with `inactiveAfter`
  moving to it. Nothing in `sync/` deletes a device.
- A device that has enrolled but never pulled pins tombstones exactly as it
  does today. The first pull seeds its own cursor row even when the page
  comes back empty, and the maintenance pass seeds anything that enrolled
  and then went quiet.
- Sync's GC is bounded and resumable in both directions, and reaches auth
  only by asking: it pages over its own cursor table checking membership,
  and asks for devices enrolled since its last sweep. There is no port that
  enumerates accounts or devices, and no cross-domain event --
  `accounts.findAll()` in `SyncMaintenance` is removed rather than replaced,
  with tombstone collection driven from the change log's own candidate
  accounts.
- A new ADR records the slicing rule and its two consequences, ADR-0022
  gains a pointer to it, and `backend/CLAUDE.md` plus
  `backend/doc/architecture.md` are corrected in the same pass.
- `./gradlew test` and `python3 tool/smoke_test.py` pass, including a
  sibling-device test covering the first pull of a device enrolled before a
  purge.

# Evidence

- architecture-and-drift-review.md B5, the original finding, which saw the
  DTO symptom rather than the boundary that causes it.
- `auth/AuthService.kt:3-8` and `account/AccountKeyService.kt:3` -- the two
  halves of the cycle.
- `sync/SyncService.kt:215`, `:228-233`, `:236-261` -- sync reading device
  cursors, deleting device rows, and writing liveness.
- `sync/SyncMaintenance.kt:22,35` -- `accounts.findAll()` per pass.
- `config/DeviceTokenAuthFilter.kt:3-4` -- authentication in the
  composition root.
- `auth/AuthController.kt:35-36` -- server discovery served from auth.
- `frontend/lib/auth/` -- the client's single feature covering account,
  devices, keys and keyring.
