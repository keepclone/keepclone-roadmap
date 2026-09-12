# Plan

## Analysis

What the code does today, in the order this task meets it:

```yaml
the_figure:
  account/AccountStorageService.kt: >-
    asks `SnapshotStorage` and `BlobStorage` (declared in
    `account/AccountStorage.kt`, implemented in sync/ and attachment/) and
    sums. Both sums are over `content_bytes` and `size_bytes`.
  account/dto/AccountDtos.kt: >-
    `AccountStorageResponse(snapshots, blobs, totalBytes)`; the KDoc says
    totalBytes "is the figure a quota would be enforced against".
the_account_row:
  account/Account.kt: id, created_at, last_seq. JPA entity; Hibernate is
    `validate`, so a column added by migration must appear here too.
  account/AccountRepository.kt: >-
    `lockAndReadLastSeq` — a native `select ... for no key update`, the
    lock mode chosen so it conflicts with push's `update accounts` and not
    with the `for key share` an insert referencing the account takes.
    `AccountSequence.hasAdvancedSince` is the published port over it and
    its KDoc argues the mode.
the_push:
  sync/SyncService.kt push(): >-
    `snapshots.lockAccount()` (pg_advisory_xact_lock) → `refusedRecords()`
    → store each group not refused. `refusedRecords` groups by recordId,
    checks shape via `SnapshotDto.fault()`, then the expectation via
    `movedPast()`, which excludes the group's own clientChangeIds so a
    replay is not refused. A refused group is a list of
    `RejectedSnapshotDto(clientChangeId, field, reason)`.
  sync/dto/SyncDtos.kt: >-
    the reason constants (`RECORD_ID_MALFORMED` … `RECORD_VERSION_MOVED`)
    and `SNAPSHOT_CONTENT_MAX_LENGTH`, which is measured in UTF-16 units.
  sync/SnapshotsRepository.kt: >-
    `findSeq(accountId, clientChangeId)` says whether a snapshot is a
    replay; `storageFigures` is the port's implementation.
the_upload:
  attachment/AttachmentService.kt upload(): >-
    deliberately not @Transactional — the body is read off the socket via
    `readCapped` first — then `blobs.upsert(accountId, hash, bytes)`, one
    statement. `BlobsRepository.existing(accountId, hashes)` answers which
    of a list the account already holds.
  attachment/dto/AttachmentDtos.kt: the blob refusal codes.
the_refusals:
  config/ApiExceptionHandler.kt: >-
    one @ExceptionHandler per exception type → `{"error": code}`; 413 for
    `BlobTooLargeException`. Every type it imports is listed under `via`
    in `backend/doc/slices/config/meta.yml`.
the_registry:
  backend/doc/slices/{sync,attachment,config}/meta.yml: >-
    `may_depend_on[].via` names each class a slice may import from
    another. A new class imported across a boundary that is not listed is
    a `cairn arch check` finding, even when the edge exists.
the_smoke_test:
  backend/tool/smoke_test.py: >-
    argparse with `--base-url`; section 9d reads `/account/storage` before
    and after a push, an upload and a purge. It cannot reach the database.
the_docs:
  backend/doc/architecture/api.md: >-
    "Bounding an *account* rather than one object is a separate, unbuilt
    concern — the figure … now exists, below, and nothing yet refuses
    anything on the strength of it." Section on GET /account/storage.
  backend/doc/architecture/persistence.md: "A snapshot's size is generated,
    not written"; the pgjdbc `Instant` trap.
  backend/README.md: "Before exposing it beyond your own network" names
    TLS and open registration; nothing about request rate.
  application.yml: `keepclone.attachment.max-blob-size` comment says
    "There is deliberately no account-wide ceiling here".
```

## Implementation Strategy

One new class in `account/` answers "does N more bytes fit", and the two
writers ask it. Everything else is plumbing around that.

```yaml
StorageCeiling (account/StorageCeiling.kt):
  reads: >-
    the account's `storage_limit_bytes` and `storage_limit_until` with a
    native `for no key update` read on `AccountRepository`, mirroring
    `lockAndReadLastSeq` — so two writers checking the same account
    serialize on the row, and a concurrent insert's `for key share` is not
    queued behind them. The caller must be in a transaction, exactly as
    `AccountSequence` already requires, and the KDoc says so.
  limit in force: >-
    the row's bytes when `until` is null or in the future; otherwise the
    deployment's `default-bytes`; otherwise none. `Instant.now()` as the
    rest of the backend does; no Clock bean exists and none is added.
  figure: the two ports the slice already declares, summed as
    `AccountStorageService` sums them.
  answer: >-
    `roomFor(accountId, bytes): Boolean`, plus `requireRoom(accountId,
    bytes)` throwing `AccountFullException` for the upload path. The
    reason code `ACCOUNT_FULL = "account_full"` is defined once, here,
    and imported by both writers.

push (sync/SyncService.refusedRecords):
  after the shape check and after `movedPast`, per group in request
  order: bytes = sum of UTF-8 byte length of `contentJson` over the
  group's snapshots that are not replays (`findSeq` null), and a running
  total of bytes this push has already accepted; refuse the group with
  `ACCOUNT_FULL`, field null, when `roomFor(accountId, accepted + bytes)`
  is false. The row lock joins the advisory lock the method already
  holds; `nextSeq` takes the same row lock later in the same transaction,
  so no new wait appears.

upload (attachment/AttachmentService.upload):
  after `readCapped` and the digest check: if `blobs.existing(accountId,
  [hash])` is non-empty, upsert as today — a dedup hit adds nothing and is
  never refused. Otherwise `requireRoom(accountId, bytes.size)` and the
  upsert run in one short transaction — a private `@Transactional`
  method on a collaborator or `TransactionTemplate`, not on `upload`
  itself, whose KDoc explains why the read stays outside. Refused as
  507 `account_full` through a new handler in `ApiExceptionHandler`.

the answer (account/dto + AccountStorageService):
  `AccountStorageResponse` gains `limitBytes: Long?` and `limitUntil:
  Instant?`; `non_null` inclusion drops them when the account is
  unbounded. `limitUntil` is absent for an account bounded only by the
  deployment default.

configuration:
  `AccountStorageProperties` (`keepclone.account.storage`) with
  `defaultBytes: DataSize?` — null by default, commented in
  `application.yml` in the register of the existing comments: what it
  bounds, why absent means unlimited, that a hosted box sets 0.

the migration (V4__account_storage_limit.sql):
  two nullable columns on `accounts`, with the comment carrying why they
  are nullable and who writes them (an operator by hand; F081 later).
```

Shapes rejected on the way, so the executor does not re-open them:

- **Refusing the whole push** — ADR-0035's first rejected alternative.
- **Taking only the advisory lock on upload** — the lock is defined in
  `sync/SnapshotsRepository`, and reaching it from `attachment/` would
  be the first arrow into `sync/`. The row lock is `account/`'s own, and
  is what `AccountSequence` already uses for the same purpose.
- **Counting `contentJson.length`** — that is UTF-16 units, which is what
  the 1 MiB cap measures and not what `content_bytes` stores
  (`octet_length`). The ceiling counts UTF-8 bytes so the figure moves by
  exactly what was checked. The envelope is ASCII today, so the two
  coincide; the choice is about what the number means.
- **A `Clock` bean for expiry** — nothing else in the backend has one;
  tests set `storage_limit_until` in the past by SQL through the
  `JdbcClient` the attachment tests already inject.
- **A test-only default limit for the smoke test** — the smoke test
  cannot reach the database, so it learns the stack's default from a
  flag (below) and otherwise checks only the unbounded shape.

## Files to Modify

```yaml
new:
  backend/src/main/resources/db/migration/V4__account_storage_limit.sql:
    the two nullable columns
  backend/src/main/kotlin/com/keepclone/backend/account/StorageCeiling.kt:
    the check, `AccountFullException`, `ACCOUNT_FULL`
  backend/src/main/kotlin/com/keepclone/backend/account/AccountStorageProperties.kt:
    `keepclone.account.storage.default-bytes`
  backend/src/test/kotlin/com/keepclone/backend/account/StorageCeilingApiTest.kt:
    the claims under Definition of done, driven over HTTP

modified:
  backend/src/main/kotlin/com/keepclone/backend/account/Account.kt:
    the two fields, so Hibernate's validate passes
  backend/src/main/kotlin/com/keepclone/backend/account/AccountRepository.kt:
    the locking read of the limit columns
  backend/src/main/kotlin/com/keepclone/backend/account/AccountStorageService.kt:
    fills the two new response fields
  backend/src/main/kotlin/com/keepclone/backend/account/dto/AccountDtos.kt:
    `limitBytes`, `limitUntil`; the KDoc sentence "a quota would be
    enforced against" becomes "is enforced against"
  backend/src/main/kotlin/com/keepclone/backend/sync/SyncService.kt:
    the ceiling step in `refusedRecords`
  backend/src/main/kotlin/com/keepclone/backend/attachment/AttachmentService.kt:
    the dedup short-circuit, then check-and-upsert in one transaction
  backend/src/main/kotlin/com/keepclone/backend/config/ApiExceptionHandler.kt:
    `AccountFullException` → 507 `account_full`
  backend/src/main/resources/application.yml:
    the new property; the max-blob-size comment stops saying no
    account-wide ceiling exists
  backend/src/test/kotlin/com/keepclone/backend/support/ApiTestClient.kt:
    only if a helper is missing; `accountStorage`, `push`, `uploadBlob`,
    `purgeRecord`, `purgeSnapshots`, `collectBlobs`, `createKeyMaterial`
    all exist
  backend/tool/smoke_test.py:
    9d asserts `limit_bytes` and `limit_until` absent on a fresh account;
    a new `--storage-default-bytes N` flag, when given, drives just-over
    on a fresh account and asserts the refusal and `limit_bytes == N`
  backend/docker-compose.yml:
    passes `KEEPCLONE_ACCOUNT_STORAGE_DEFAULT_BYTES` through to the
    backend when set, so a stack of one's own can be bounded for the
    smoke test; see Risks for the empty-value case
  backend/doc/slices/sync/meta.yml, attachment/meta.yml, config/meta.yml:
    `via` gains `StorageCeiling` (sync, attachment), `ACCOUNT_FULL`
    (sync), `AccountFullException` (attachment, config)
  backend/doc/slices/README.md: the port table rows for those edges
  backend/doc/slices/account/account.md: a section on the ceiling and
    what it locks, beside "The port this slice publishes about last_seq"
  backend/doc/slices/sync/sync.md, attachment/attachment.md: where the
    check sits in each writer, under "The rules that live here"
  backend/doc/architecture/api.md: >-
    the limit, both refusals, the new fields; "nothing yet refuses
    anything on the strength of it" goes
  backend/doc/architecture/persistence.md: the two columns, and that the
    check's row lock is the `for no key update` already argued
  backend/README.md: >-
    the "Before exposing it" paragraph names the request-rate bound as the
    proxy's, with an nginx `limit_req` example per IP and per bearer
    token; "A stack of your own" shows the bounded-stack variable
  backend/CLAUDE.md: one bullet under the rules that matter — the ceiling
    never refuses purge, collect or key material
  doc/architecture/wire-contract.md: `account_full` beside the other codes
  doc/adr/0035-an-accounts-storage-is-bounded.md: `built: full`
  doc/adr/0016-snapshot-cadence-and-retention.md: a revision line —
    enforcement exists (F035)
  doc/adr/0014-attachments-as-content-addressed-blobs.md: a revision line
    — the ceiling that made collection load-bearing now exists
```

## Task Checklist

1. Baseline: `cd backend && ./gradlew test --rerun-tasks` green, and note
   the count.
2. `V4` migration and the two `Account.kt` fields; the suite still boots
   (Hibernate validate).
3. `AccountStorageProperties`, registered the way `AttachmentProperties`
   is, and the `application.yml` entry.
4. `AccountRepository`: the locking read of the limit columns.
   `timestamptz` comes back as `OffsetDateTime`, not `Instant` — the
   persistence doc's trap.
5. `StorageCeiling`: limit in force, figure, `roomFor`, `requireRoom`,
   `AccountFullException`, `ACCOUNT_FULL`. KDoc: what it locks, that the
   caller must be transactional, and why the bytes are UTF-8.
6. `refusedRecords`: the ceiling step after `movedPast`, cumulative in
   request order, replays excluded.
7. `AttachmentService.upload`: dedup short-circuit; check-and-upsert in
   one transaction after the read; handler → 507.
8. `AccountStorageResponse` and `AccountStorageService`: the two fields.
9. The registry: three `meta.yml` files and the README port table;
   `cairn arch check` clean.
10. `StorageCeilingApiTest` proving the claims below; `--rerun-tasks`
    run green.
11. Smoke test flag, compose passthrough, and a run against a stack of
    one's own both unbounded and bounded.
12. Docs, in the order listed under Files to Modify; the three ADR
    edits last.

## Boundaries

- **`SnapshotsRepository.appendSnapshot`, `nextSeq`, `lockAccount` and the
  `V3` generated column are not touched.** The figure the ceiling reads
  is correct because nothing writes it; a "small optimisation" that
  measures the envelope on the write path would be a second definition.
- **No statement added here names `content_json` or `bytes`** in SQL. The
  incoming bytes are measured on the DTO string and the blob's
  `ByteArray`, which is the same measurement the existing caps make.
- **`SnapshotStorage` and `BlobStorage` stay in `account/`**, and
  `StorageCeiling` joins them there. Nothing new points into `sync/`, and
  `account/` still imports neither storing slice.
- **`SNAPSHOT_CONTENT_MAX_LENGTH` and its UTF-16 measurement are not
  changed** to match the ceiling's bytes. They cap one snapshot and are
  argued separately in `SyncDtos.kt`.
- **`AttachmentService.upload` stays non-transactional as a method.** The
  body read stays outside any transaction; only check-and-upsert go in
  one.
- **`server.tomcat.max-swallow-size` and `max-blob-size` are not touched.**
  A 507 refuses after the read, like `hash_mismatch`, so the swallow
  bound is not in play.
- **No endpoint sets the limit, and no registration change.** Both are
  `F081`'s (ADR-0036). An operator sets the columns by SQL; the docs say
  so.
- **`records:purge`, `snapshots:purge`, `blobs:collect` and
  `PUT /account/key-material` do not call the ceiling**, and their
  services are not edited.
- **Nothing under `frontend/` changes.** What the client does with
  `account_full` and 507 is `F077`'s; today it classifies 507 as a defect
  and keeps the rows queued, which is survivable until then.
- **No column attributes a blob to a note**, and the figure stays two
  sums — backend/CLAUDE.md's rule, unchanged by bounding it.

## Definition of done

```sh
cd backend && ./gradlew test --rerun-tasks   # green; count grew by this task's tests
cairn arch check                             # no findings
grep -n "content_json\|content_bytes\|size_bytes" backend/src/main/kotlin/com/keepclone/backend/account/StorageCeiling.kt backend/src/main/kotlin/com/keepclone/backend/account/AccountRepository.kt
                                             # returns nothing — the new query names storage_limit_* only,
                                             # and the KDoc speaks of the two figure ports, not the columns
grep -rl "StorageCeiling" backend/src/main/kotlin/com/keepclone/backend/sync backend/src/main/kotlin/com/keepclone/backend/attachment
                                             # exactly SyncService.kt and AttachmentService.kt
grep -c "roomFor\|requireRoom" backend/src/main/kotlin/com/keepclone/backend/account/KeyMaterialService.kt
                                             # 0 — key material never asks the ceiling
grep -n "nothing yet refuses" backend/doc/architecture/api.md
                                             # returns nothing
grep -n "no account-wide ceiling" backend/src/main/resources/application.yml
                                             # returns nothing
grep -n "limit_req" backend/README.md        # at least one hit
grep -n "^built: full" doc/adr/0035-an-accounts-storage-is-bounded.md
                                             # one hit
cd backend && python3 tool/smoke_test.py     # exit 0 against an unbounded stack of your own
cd backend && python3 tool/smoke_test.py --storage-default-bytes 4096
                                             # exit 0 against a stack started with that default
```

Claims the test suite has to prove, each over HTTP:

- a push just under the limit stores; the same push one byte over is
  refused as `account_full` with every snapshot of that group named and
  field null, status 200, and nothing of it in a sibling's pull
- in one push, a group that fits is stored beside one that does not; a
  later smaller group is stored after a larger one was refused
- a replayed push of stored snapshots is acknowledged with the same
  sequences however full the account is
- an upload just under the limit answers 201 and moves the figure; one
  byte over answers 507 `account_full` and the figure does not move
- an upload of a hash the account already holds answers 200 with the
  account at its limit
- two uploads racing for the last of the room end with one stored and
  one 507 (the interleaving pattern `BlobCollectionTest` already uses)
- with the account at its limit, `records:purge`, `snapshots:purge`,
  `blobs:collect` and `PUT /account/key-material` all succeed, and a
  push fits again after the purge
- an account whose `until` has passed is bounded by the deployment
  default when one is configured (`@TestPropertySource`) and unbounded
  when none is
- `GET /account/storage` carries `limit_bytes` and `limit_until` for a
  bounded account, `limit_bytes` alone for one bounded by the default,
  neither for an unbounded one

## Risks

- **The row lock changes push's lock order.** Push holds the advisory
  lock, then takes the row lock in the ceiling step, then again in
  `nextSeq`; collect takes the row lock via `AccountSequence` with no
  advisory lock. Both orders acquire the row lock last, so no cycle. A
  deadlock in the suite's racing tests would show it.
- **UTF-8 bytes versus `octet_length`.** If the two ever disagreed the
  figure would move by a different amount than was checked; the
  just-under/just-over pair for push is what would show it.
- **Compose passthrough of an unset variable.** `${VAR:-}` hands Spring an
  empty string, and how the binder treats an empty `DataSize` is not
  known. If empty does not bind as absent, pass the variable only from a
  compose override file or the README's one-liner, and say so in the log.
- **The smoke test's bounded run needs a stack of one's own.** The shared
  dev stack must not be started bounded; the README's "A stack of your
  own" is where the variable is shown.
- **`limit_until` on the wire is an `Instant` in a data class**, which
  Jackson 3 serialises as ISO-8601 — the same shape `created_at` already
  takes on `/auth/devices`, so no new trap, but the smoke test should
  read it as a string and not parse it.
