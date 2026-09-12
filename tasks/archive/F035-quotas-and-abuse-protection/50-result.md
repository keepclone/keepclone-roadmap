# Result

## Commit

```text
feat(backend): hold an account to its storage limit, and leave a way out

GET /account/storage answered what an account holds and nothing refused
on the strength of it. A push now refuses a record that would carry the
account past its limit as account_full and stores every record that
fits; an upload of a new blob answers 507. A replay and a dedup hit are
never charged, and purges, blob collection and key material never ask,
so a full account can always free itself.

The limit is two nullable columns on the account row, or a deployment
default that is absent unless set, so a self-hosted box stays unbounded.
The request rate stays the proxy's, and the README shows how.

Closes F035
```

## Summary

One check, `StorageCeiling` in `account/`, answers whether N more bytes fit
and holds the account row (`for no key update`) until the caller commits.
Push asks it per record group after shape and version, cumulatively in
request order, charging only snapshots not already stored. Upload asks it
for a blob the account does not hold, in one short transaction after the
body has been read. `GET /account/storage` gains `limit_bytes` and
`limit_until`, absent when unbounded.

Where to look first: `SyncService.refusedRecords` (the loop was
restructured so the ceiling runs for records with no version claim too),
`AttachmentService.store` (the transaction boundary, and the two accepted
edges of a dedup check read before the lock), and `StorageCeiling.roomFor`
(`Propagation.MANDATORY`).

## Changes

```yaml
new:
  db/migration/V4__account_storage_limit.sql: >-
    storage_limit_bytes (bigint, >= 0) and storage_limit_until
    (timestamptz), both nullable
  account/StorageCeiling.kt: >-
    ACCOUNT_FULL, AccountFullException, StorageLimit; roomFor and
    requireRoom (locking, MANDATORY), limitOf (unlocked, for the answer)
  account/AccountStorageProperties.kt: >-
    keepclone.account.storage.default-bytes, DataSize?, null by default,
    negative refused at startup
  test/account/StorageCeilingApiTest.kt: 14 tests, no default configured
  test/account/StorageCeilingDefaultApiTest.kt: 3 tests, default-bytes=64B
modified:
  account/Account.kt: the two fields, so Hibernate validate passes
  account/AccountRepository.kt: lockAndReadStorageLimit + projection
  account/AccountStorageService.kt: fills limit_bytes / limit_until
  account/dto/AccountDtos.kt: the two fields; KDoc says "is enforced"
  account/AccountSequence.kt: KDoc — a new blob's upload now waits on it
  sync/SyncService.kt: >-
    refusedRecords: shape, then version, then room; bytesAdded excludes
    stored change ids and measures UTF-8
  attachment/AttachmentService.kt: >-
    store(): dedup hit unlocked as before; otherwise requireRoom + upsert
    through TransactionOperations
  attachment/AttachmentProperties.kt: KDoc no longer says the total is unbuilt
  config/ApiExceptionHandler.kt: AccountFullException -> 507 account_full
  resources/application.yml: >-
    the property, documented and commented out; max-blob-size comment
    points at it
  docker-compose.yml: value-less KEEPCLONE_ACCOUNT_STORAGE_DEFAULT_BYTES
  tool/smoke_test.py: >-
    9e: a fresh account's limit fields; with --storage-default-bytes N,
    push and upload one byte past N refused and nothing stored. The health
    wait also survives the connection reset a just-recreated container
    answers with
  doc/slices/{sync,attachment,config}/meta.yml, doc/slices/README.md: the ports
```

## Tests

```text
./gradlew test --rerun-tasks      BUILD SUCCESSFUL — 180 tests, 0 failures
                                  (baseline 163; +14 +3 new)
cairn arch check                  no findings
cairn adr check                   no findings
grep content_json|content_bytes|size_bytes StorageCeiling.kt AccountRepository.kt
                                  no hit
grep -rl StorageCeiling sync/ attachment/
                                  SyncService.kt, AttachmentService.kt
grep -c roomFor|requireRoom KeyMaterialService.kt    0
grep "nothing yet refuses" api.md                    no hit
grep "no account-wide ceiling" application.yml       no hit
grep limit_req backend/README.md                     5 hits
grep "^built: full" ADR-0035                         1 hit
smoke_test.py, own stack on :8095, unbounded         96/96, exit 0
smoke_test.py --storage-default-bytes 4096, same stack restarted bounded
                                                     99/99, exit 0
smoke_test.py (health-wait fix), run straight after recreating the container
                                                     99/99, exit 0; the
                                                     unfixed script exits with
                                                     ConnectionResetError
```

Each claim in the Definition of done is a test driven over HTTP. Because
every new test passed first time, four mutations were run and each was
caught (row lock removed, replays counted, `<` for `<=`, no running
total) — the log lists which tests failed.

After the suite, one KDoc sentence in `SyncService.refusedRecords` was
reworded; it compiles, and no code changed.

Not run: `frontend/test_live/`. The wire change is additive (two optional
fields, one new reason code, one new status), and the plan's gate does not
name it.

## Documentation

```yaml
updated:
  backend/doc/architecture/api.md: >-
    the limit, both refusals, what adds nothing, the four calls that never
    ask, the proxy's rate bound; the storage example and its new fields;
    "nothing yet refuses" gone
  backend/doc/architecture/persistence.md: >-
    a ninth load-bearing detail — the two columns, the row lock, the lock
    order; the collection-rail sentence about uploads corrected
  backend/doc/slices/account/account.md: "The ceiling, and what it locks"
  backend/doc/slices/sync/sync.md, attachment/attachment.md: where each check sits
  backend/README.md: >-
    nginx limit_req per IP and per token (with client_max_body_size, whose
    1m default would turn a blob upload into a 413); bounding storage by
    default and per account by SQL; a bounded stack of one's own
  backend/CLAUDE.md: >-
    a rule that the ceiling never refuses a way out; two native queries
    on AccountRepository, not one
  doc/architecture/wire-contract.md: >-
    account_full on both writers, and what today's client does with each
  doc/adr/0035: built full; the closing "until it lands" sentence
  doc/adr/0016, 0014: a 2026-09-12 revision each
  doc/adr/README.md: >-
    0035 built; 0014 corrected to built (its frontmatter has said full
    since F071)
  doc/architecture/scope-and-limits.md: >-
    the storage-metrics endpoint no longer listed as unbuilt (stale since
    F027); what the client still lacks is named, F041 and F077
left_alone:
  - doc/adr/0028 §3's "quota" under temporary — F077's, per ADR-0035 §3
  - every frontend file — Boundaries
```

## Follow-up

- **A bounded stack is not safe for today's client until `F077` lands.**
  The plan said the client classifies 507 as a defect. It does not reach
  the classifier: `BlobService.uploadPending` leaves the blob pending and
  retries it each tick, and the note waits under `blobsNotYetStored`, a
  hold that is never reported — so the user is told nothing. A push
  refusal carrying `account_full` is held as `rejectedPermanently`:
  reported as content the server will never accept, and not sent again
  until a newer version of the note supersedes it or the user retries —
  freeing space does not release it. `F077` owns both, and its
  description predates this; `F081` should not land before it.
