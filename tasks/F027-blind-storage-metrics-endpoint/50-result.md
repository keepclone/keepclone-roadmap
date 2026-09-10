# Result

## Commit

```
feat(backend): say what an account is storing, without reading any of it

The figures ADR-0016 sketched exist, widened to what an account actually
holds. GET /account/storage answers snapshot count and bytes, blob count
and bytes, and their sum -- the number a quota would be enforced against
-- and records:fetch answers, per record it returns, what that record's
history costs. pull deliberately carries no figure.

Nothing reads content to produce either. A snapshot's size is now a
stored column Postgres generates from content_json, so the one place the
envelope is measured is that column's own definition; blobs already had
size_bytes for the same reason. The count is over versions carrying
content, so a record left holding only a tombstone reads as zero and
zero.

The account owns the question and neither answer, so account/ declares
two ports that sync/ and attachment/ implement. The ordinary direction
was unavailable in both cases: account -> attachment closes a cycle
against the edge already there, and account -> sync would be the first
arrow ever pointing into sync/.

Closes F027
```

## Summary

Three pieces, and the middle one is the part worth reviewing.

```yaml
a stored size: >-
  `V3__snapshot_content_bytes.sql` adds
  `content_bytes integer generated always as (octet_length(content_json))
  stored` and recreates the account/record index with
  `include (content_bytes)`. Push and `appendSnapshot` are untouched -- a
  generated column has no write path to keep honest, and the `alter`
  computes it for rows already stored. It is the only place in the
  repository outside a doc where a snapshot's content is measured.

inverted ports: >-
  `account/AccountStorage.kt` declares `StorageFigures`, `SnapshotStorage`
  and `BlobStorage`; `sync/SyncSnapshotStorage` and
  `attachment/AttachmentBlobStorage` implement them.
  `AccountStorageService` asks both and sums. Every arrow points at
  `account/`, nothing points into `sync/`, and `account/` imports neither
  slice. This reverses the idiom every other port on this side follows,
  which is why it is argued in five places rather than one -- see
  Documentation.

figures per record: >-
  `SnapshotsRepository` gained two aggregates; `SyncService.fetchRecords`
  puts the grouped one on the response as `storage_by_record_id`. The
  field is nullable on the shared `PullResponse` and left null by `pull`,
  where `non_null` inclusion drops it from the JSON entirely. Additive, so
  the API floor did not move.
```

Where a reviewer should look first: `AccountStorage.kt` (does the KDoc make
the inversion survive a later tidy-up?) and `V3__snapshot_content_bytes.sql`
(is `generated` the right call against a plain column written by the
insert?). Both were settled in preparation; the code is where the argument
had to land.

## Changes

```yaml
new:
  backend/src/main/resources/db/migration/V3__snapshot_content_bytes.sql: >-
    the generated column and the covering index, carrying why it is
    generated where `size_bytes` is written.
  backend/src/main/kotlin/com/keepclone/backend/account/AccountStorage.kt: >-
    `StorageFigures`, `SnapshotStorage`, `BlobStorage` -- the ports, and the
    KDoc saying why they are declared on the asking side.
  .../account/AccountStorageService.kt: asks both ports, sums, answers.
  .../account/AccountStorageController.kt: `GET /account/storage`.
  .../sync/SyncSnapshotStorage.kt: implements `SnapshotStorage`.
  .../attachment/AttachmentBlobStorage.kt: implements `BlobStorage`.
  .../test/.../account/AccountStorageApiTest.kt: five tests over HTTP.

modified:
  .../sync/SnapshotsRepository.kt: >-
    `storageFigures` and `storageFiguresByRecordId`. Neither names
    `content_json`; the count is over `content_bytes`.
  .../attachment/BlobsRepository.kt: `storageFigures`, over `size_bytes`.
  .../account/dto/AccountDtos.kt: `StorageFiguresDto`, `AccountStorageResponse`.
  .../sync/dto/SyncDtos.kt: `RecordStorageDto`, and the nullable map.
  .../sync/SyncService.kt: `fetchRecords` fills it; nothing else changed.
  .../test/.../support/ApiTestClient.kt: `accountStorage(token)`.
  .../test/.../sync/SyncApiTest.kt: four tests for the fetch field.
  backend/tool/smoke_test.py: a new section 9d, plus checks in 7 and 10.
  backend/doc/slices/{README,sync/meta,attachment/meta}.yml: the new edges.
  backend/doc/slices/{account,sync,attachment}/*.md: the inversion, per side.
  backend/doc/architecture/{api,persistence}.md: the endpoint, the field,
    the generated column.
  backend/doc/architecture/slices.md, backend/doc/architecture.md,
  backend/CLAUDE.md: the shape of the addition.
  doc/architecture/wire-contract.md: the log has a seventh column.
  doc/adr/0016-…md, doc/adr/0025-…md: a revision each.
```

## Tests

```yaml
backend gate:
  command: cd backend && ./gradlew test --rerun-tasks
  baseline: green (the run before the first edit; it reported no count)
  result: green -- 163 tests, 0 failures, 0 errors, 0 skipped, of which
    9 are new here

  note: >-
    The first baseline run answered `UP-TO-DATE` on every task and executed
    no test. `--rerun-tasks` is what made it a baseline, and the closing run
    uses the same flag so the two compare.

new tests:
  AccountStorageApiTest:
    - a fresh account reads zero rather than nothing   # pins the coalesce
    - the figures move by exactly what was stored      # push + upload
    - a purge takes the figures back down by what it removed
    - an account is told its own figures and never another's
    - an anonymous caller is told nothing about any account
  SyncApiTest:
    - fetching by id says what each record's history costs
    - a record left holding only a tombstone costs nothing
    - a record the account does not hold appears in neither answer
    - a pull carries no storage figures at all

  two of them are about a shape rather than a number: >-
    The isolation test gives the two accounts payloads of *different* sizes,
    so a leak reads as a wrong number rather than only as a wrong id. The
    pull test asserts on the response body rather than a deserialized DTO,
    because a null field and an absent one are the same object and only one
    of them is the contract.

mechanical gate lines:
  cairn arch check: no findings
  cairn adr check: no findings
  account/ imports sync or attachment: nothing
  interface SnapshotStorage / BlobStorage: two lines
  octet_length or length(content_json) in main/kotlin: nothing
  sum(size_bytes) / sum(content_bytes): both present
  /account/storage and storage_by_record_id in smoke_test.py: present
  V1__init.sql / V2__attachment_blobs.sql: untouched

not executed, by design:
  backend/tool/smoke_test.py: >-
    Written and syntax-checked, never run. It goes against the machine-wide
    stack on :8080 that every worktree shares, so it belongs to no task's
    done gate (root CLAUDE.md) and rebuilding that stack would replace
    everybody's. Run it with `docker compose up --build -d` from `backend/`
    followed by `python3 tool/smoke_test.py`; the new checks are section
    `9d. storage figures` plus two additions to sections 7 and 10.
  the migration on a table with rows: >-
    Every test starts from an empty Testcontainers database, so `V3` has
    only ever been applied to an empty `sync_snapshots`. The `alter`
    computes the column for existing rows and needs no backfill, but that
    path has not been exercised against real data -- and cannot be, since
    no instance is deployed.
```

## Documentation

```yaml
updated:
  doc/adr/0016-snapshot-cadence-and-retention.md: >-
    A revision. The metrics exist; the retention policy stays deferred and
    `built_note` now says which half is which. It also corrects the sketch
    this record made: not `sum(length(content_json))` grouped at read time,
    and not `count(*)`.
  doc/adr/0025-backend-slices-own-their-tables.md: >-
    A revision, and the substantive one. A port may be declared by the
    consumer where the ordinary direction would close a cycle or violate a
    recorded direction -- with the condition stated so it does not spread,
    and the cost named: nothing at a call site says why the interface is
    where it is.
  backend/doc/architecture/api.md: the endpoint, the field, and why `pull`
    carries none. The "bounding an account is unbuilt" line was stale and
    now says what exists and what does not.
  backend/doc/architecture/persistence.md: an eighth load-bearing detail --
    the generated column, the covering index, why it is generated where
    `size_bytes` is written, and that the `alter` rewrites the table.
  doc/architecture/wire-contract.md: the log had six columns and has seven.
  the three slice pages: the inversion, argued from each side's own angle.

deliberately left alone:
  doc/design-notes/2026-09-10-attachments-as-blobs.md: >-
    It shows `sum(length(content_json))`, which is not what was built. A
    design note is dated thinking and is not edited; the ADR revision is
    where the correction belongs.
  doc/architecture/account-records.md: >-
    It describes what `records:fetch` is *for* -- bootstrap -- and does not
    enumerate its response. The new field changes nothing it claims.
  backend/src/main/kotlin/.../config/SecurityConfig.kt: >-
    Not a doc, but the same reasoning: `/account/storage` is authenticated
    because it is not on the public list, and every edit to that list is a
    chance to make something public by accident.
```

## Follow-up

```yaml
not done, and not this task's:
  quota enforcement: >-
    `F035`. The figure exists and nothing refuses anything on the strength
    of it. It needs a typed outbox hold reason no task carries yet.
  a ranked "which records cost most" query: >-
    `F028` needs it to find retention candidates and is where its shape gets
    argued. Deliberately absent here.
  a cap on how many record ids a fetch may name: >-
    `FetchRecordsRequest.recordIds` is uncapped, as it was. Bounding a
    request is a separate question from bounding an account, and adding one
    here would be a refusal no client is written to expect.
  the surfaces: `F041` and `F028` render these figures; nothing under
    `frontend/` was touched.

uncovered by the work:
  the covering index is unproven: >-
    `include (content_bytes)` buys an index-only scan only when the
    visibility map is current, so a freshly written account still touches
    the heap. Nothing here measures it. What would show a real miss is
    `explain` on the account aggregate naming a sequential scan, and there
    is no data anywhere to run it against yet.
  fetchRecords reads two statements, not one snapshot: >-
    Both run in one `readOnly` transaction under READ COMMITTED, so a push
    committing between them can leave a count one version ahead of the head
    returned. Momentarily generous, never wrong about a record; noted on the
    DTO. Making it exact would mean a repeatable-read transaction for a
    figure nobody reads that closely.
