# Plan

## Analysis

The server has no blob storage of any kind. What exists is the shape to
copy and the two things this slice has to reach.

```yaml
sync/:
  SnapshotsRepository.kt: >-
    The idioms this table needs, already argued in place - `insert ... on
    conflict do nothing returning`, keyset scans (`accountsWithTombstonesAfter`),
    a delete whose rail is a SQL predicate rather than a Kotlin branch
    (`purge`). `JdbcClient` and plain SQL, not JPA.
  lockAccount / nextSeq: >-
    `push` takes `pg_advisory_xact_lock` on the account, then bumps
    `accounts.last_seq` in the same transaction. That row-level write is
    what rail 3 has to serialize against.
  status: unchanged by this task.

account/:
  Account.kt: "`lastSeq`, a JPA column."
  KeyMaterialService.kt:134: >-
    `accounts.findById(id).map { it.lastSeq > 0 }` - `account/` already
    reads this column through its own repository, so the new port sits
    beside an existing reader rather than introducing the practice.

config/:
  ApiExceptionHandler.kt: >-
    Every failure maps to `{"error": "..."}`. New codes are added here, in
    the same one-line-per-exception form.
  SecurityConfig.kt: >-
    `anyRequest().authenticated()` - the new routes need no entry. Nothing
    about them is anonymous.

server/:
  API_VERSION: >-
    1, and it stays 1. "A new optional field or a new endpoint is additive
    and leaves it alone" (ADR-0029, and the KDoc on the constant).

registry:
  backend/doc/slices/: >-
    Eight slices; `cairn arch check` reports any tracked path under
    `src/main` or `src/test` that no slice owns, and any import crossing an
    edge the registry does not carry. A ninth directory is therefore part
    of the change, not a follow-up.
```

Two facts about Postgres bear on the schema and are the reason the table is
not just `(account_id, hash, bytes)`:

- **Ciphertext does not compress.** Leaving `bytes` on the default
  `extended` storage makes every insert attempt a compression pass that
  cannot win. `set storage external` skips it.
- **A listing must never name the `bytes` column.** `F071` lists the whole
  stored set and `F027` sums it; both want byte counts and neither wants
  the bytes. A stored `size_bytes` makes that a property a reader can check
  by eye - the query does not mention `bytes` - rather than a claim about
  how `octet_length` detoasts.

## Implementation Strategy

A ninth slice, `attachment/`, owning one table and four calls.

```text
attachment/
  AttachmentController.kt   PUT/GET/list/collect under /attachment/blobs
  AttachmentService.kt      the transaction, the caps, the two rails
  BlobsRepository.kt        attachment_blobs, JdbcClient + plain SQL
  AttachmentProperties.kt   @ConfigurationProperties("keepclone.attachment")
  dto/AttachmentDtos.kt     the hash pattern, the wire shapes, the codes

account/
  AccountSequence.kt        NEW published port, for rail 3 only
```

### The table

```sql
create table attachment_blobs (
    account_id      uuid        not null references accounts (id) on delete cascade,
    ciphertext_hash varchar(64) not null,
    bytes           bytea       not null,
    size_bytes      integer     not null,
    created_at      timestamptz not null default now(),
    primary key (account_id, ciphertext_hash)
);
alter table attachment_blobs alter column bytes set storage external;
```

The primary key is the content address scoped by account (ADR-0014 r3), and
it is also the keyset index the listing pages on, so no second index is
added. There is no `record_id`, no reference count and no device id, and
r4/r8 are why - the comment in the migration says so, in the style
`V1__init.sql` already uses.

### The four calls

```text
PUT    /attachment/blobs/{hash}    octet-stream in, JSON out
GET    /attachment/blobs/{hash}    octet-stream out
GET    /attachment/blobs           JSON, keyset-paged (hash, size)
POST   /attachment/blobs:collect   JSON in, JSON out
```

`/attachment/...` mirrors the slice name the way `/auth/devices` and
`/sync/push` do (ADR-0025).

**Upload.** Read the body bounded by the cap and refuse past it, rather
than binding a `ByteArray` and discovering the size afterwards - the
criterion is that an oversized upload stores nothing, and a converter that
has already buffered 10 MiB has spent the cost the cap exists to avoid.
`Content-Length`, where the client sends one, is the cheap first refusal;
the bounded read is what makes the guarantee hold without it. Then hash,
compare against the path, and upsert:

```sql
insert into attachment_blobs (account_id, ciphertext_hash, bytes, size_bytes)
values (...)
on conflict (account_id, ciphertext_hash) do update set created_at = now()
returning (xmax = 0) as inserted
```

`do update` rather than `do nothing` because a dedup hit must make the blob
young again - that is the case rail 4 exists for, and `do nothing` leaves a
hole in it. `xmax = 0` is what separates 201 from 200.

**Collect.** One transaction, in this order:

1. `AccountSequence.hasAdvancedSince(accountId, observedSeq)` - a *locking*
   read of the account row. It holds that row for the rest of the
   transaction, so a push cannot allocate a sequence between the check and
   the delete. Refuse the whole proposal with 409 `account_seq_moved`.
2. Delete the named hashes older than the grace window, `returning
   ciphertext_hash`. The window is a predicate in the statement, not a
   branch in Kotlin, so no blob's timestamp is read out and the refusal is
   atomic with the delete.
3. Read back which of the named hashes still exist: those are `kept`, with
   reason `too_young`. A hash in neither set is one the account no longer
   has, and needs no entry.

**Rejected on the way.**

- *Duplicating sync's advisory-lock key in this slice.* The key is
  `hashtextextended(account_id::text, 0)`, and a second copy of that
  expression in another slice is a coupling no import scan and no registry
  field can see - the class of thing `sync.md` already has to explain in
  prose. The account row's own lock serializes against push's
  `update accounts set last_seq = ...` and needs no shared secret.
- *Not locking at all.* ADR-0014 says rail 3 "closes the gap between the
  pull and the proposal exactly". A read-then-delete without the lock
  closes it nearly, which is a different claim from the one on file.
- *A blob directory, or `@Lob` through JPA.* The first is ADR-0014's
  rejected alternative; the second is JPA doing streaming badly for a table
  with no mutable identity and no object graph.
- *`DELETE /attachment/blobs/{hash}` per orphan.* Rejected in preparation:
  a compare-and-swap value in a query string, N round trips, and no single
  answer describing what one proposal achieved.

### The port

`account/AccountSequence` publishes one question, and its KDoc has to carry
the part that is invisible at the call site: **the read locks the account
row until the caller's transaction ends.** That is the whole reason it is
not `AccountRepository.findById(...).lastSeq` at the caller.

### Configuration

```yaml
keepclone:
  attachment:
    max-blob-size: 10MB
    collection-grace-period: 1h
    list-page-size: 500
```

`server.tomcat.max-swallow-size` is raised alongside them: Tomcat aborts the
connection rather than swallowing an unread request body past 2 MB, so a
refused 10 MiB upload would reach the client as a reset instead of as the
413 the criterion names.

## Files to Modify

```yaml
new:
  backend/src/main/resources/db/migration/V2__attachment_blobs.sql: the table
  backend/src/main/kotlin/com/keepclone/backend/attachment/AttachmentController.kt: the four routes
  backend/src/main/kotlin/com/keepclone/backend/attachment/AttachmentService.kt: caps, hash check, the two rails, the transaction
  backend/src/main/kotlin/com/keepclone/backend/attachment/BlobsRepository.kt: attachment_blobs, JdbcClient
  backend/src/main/kotlin/com/keepclone/backend/attachment/AttachmentProperties.kt: the three settings
  backend/src/main/kotlin/com/keepclone/backend/attachment/dto/AttachmentDtos.kt: hash pattern, wire shapes, refusal codes
  backend/src/main/kotlin/com/keepclone/backend/account/AccountSequence.kt: the rail-3 port, and what it locks
  backend/doc/slices/attachment/meta.yml: ownership and the two edges
  backend/doc/slices/attachment/attachment.md: what lives here and the rules that do
  backend/src/test/kotlin/com/keepclone/backend/attachment/AttachmentApiTest.kt: the wire contract, over HTTP
  backend/src/test/kotlin/com/keepclone/backend/attachment/BlobCollectionTest.kt: the two rails, including the concurrent push

modified:
  backend/src/main/resources/application.yml: keepclone.attachment.*, and the swallow size
  backend/src/main/kotlin/com/keepclone/backend/config/ApiExceptionHandler.kt: the new codes
  backend/src/test/kotlin/com/keepclone/backend/support/ApiTestClient.kt: raw-body upload and download helpers
  backend/tool/smoke_test.py: a raw-body request path, and a check per call
  backend/doc/slices/README.md: the ninth row, the edge diagram, the port table
  backend/doc/slices/account/meta.yml: nothing - account gains no dependency
  backend/doc/slices/account/account.md: the port it now publishes, and why it locks
  backend/doc/architecture/persistence.md: the table's row, its owner, and the locking read as a load-bearing detail
  backend/doc/architecture/api.md: the four endpoints, the cap, the hash check, the rails
  backend/doc/architecture.md: the persistence line says seven tables
  backend/CLAUDE.md: the package list, which names the slices
  doc/architecture/wire-contract.md: the server half is built; the client half and collection are not
```

## Task Checklist

1. Migration `V2__attachment_blobs.sql`, with the comments that say what the
   table may never learn and why `bytes` is `external`.
2. `AttachmentProperties` and the `application.yml` block, including the
   swallow size and the reason it moved.
3. `BlobsRepository`: upsert-returning-inserted, fetch, keyset page,
   windowed delete-returning, survivors read.
4. `AccountSequence` in `account/`, with the lock stated in its KDoc.
5. `AttachmentService`: the bounded read and the cap, the hash check, and
   the collect transaction in the order above.
6. `AttachmentController` and the DTOs; the hash pattern lives with the wire
   shape it describes, the way `RECORD_ID_PATTERN` does.
7. New codes in `ApiExceptionHandler`.
8. The slice directory - `meta.yml` and `attachment.md` - and the registry
   edits in `backend/doc/slices/README.md`. Run `cairn arch check`.
9. Tests. What has to be proven, mechanism left to whoever writes them:
   - the same bytes uploaded twice leave one row, and the second answers 200
   - an upload naming the wrong address stores nothing
   - a blob is unreachable from another account's token, by hash
   - an oversized upload is refused with the error shape and stores nothing
   - the listing pages, and a second page continues where the first ended
   - a proposal whose `observed_seq` is stale is refused whole, and every
     named blob survives
   - a push that commits *during* a collect is not missed by rail 3
   - a blob younger than the window survives a proposal naming it, and is
     reported as kept
   - a dedup hit makes an old blob young again
   - a 404 for an absent hash carries the code `F069` acts on
10. Smoke-test checks, one per call, plus the isolation one.
11. The documentation edits listed above, in this same change.

## Boundaries

- **Do not touch `sync/`.** No method on `SnapshotsRepository`, no route
  under `/sync`, no import of `com.keepclone.backend.sync` from
  `attachment/`. `sync.md` states that nothing in the server points into
  that slice, and this task must leave that true.
- **Do not add a column to `attachment_blobs` that attributes a blob to a
  note, a record or a device** - not `record_id`, not a reference count,
  not a device id. ADR-0014 r4 and r8; the third counting question is
  permanently the client's.
- **The listing statement must not name the `bytes` column.** It is a code
  property no test can isolate, and it is what keeps `F071`'s sweep and
  `F027`'s sums from dragging an account's whole storage through heap.
- **Do not read the bytes for anything but the hash.** No content sniffing,
  no compression, no thumbnailing, no logging of a body, no `Content-Type`
  echoed back from anything but a constant. ADR-0001.
- **Do not build the storage-metrics endpoint.** `F027` owns it and depends
  on this task. No `GET /account/storage`, no account total, no per-record
  sums here.
- **Do not build a quota, an account-wide ceiling, or any refusal for
  space.** `F035` owns enforcement, and the typed hold reason a refusal
  needs does not exist in any task yet.
- **Do not build the sweep or the client-side rails.** Rails 1 and 2 live on
  the device and belong to `F071`, as does anything scheduled: nothing in
  this task runs on a cron.
- **Do not change `ADR-0014`'s `built:` field.** It stays `none` until
  `F071` lands - that revision is named in `F071`'s own criteria.
- **Do not remove "Attachments, per ADR-0014" from
  `doc/architecture/scope-and-limits.md`** or its backend counterpart. The
  feature is still unbuilt after this task; `F071` clears those.
- **Do not move `API_VERSION`.** New endpoints are additive (ADR-0029).
- **Do not touch `SNAPSHOT_CONTENT_MAX_LENGTH`** or any existing cap, and do
  not generalise the two into one setting.
- **Do not change how `push` allocates a sequence.** The account row's lock
  is taken from this slice's side only; push is not to learn that
  `attachment/` exists.

## Definition of done

```sh
cd backend && ./gradlew test                        # all green, Docker daemon up
cairn arch check                                    # no findings
grep -rn "backend.sync" backend/src/main/kotlin/com/keepclone/backend/attachment/   # nothing
grep -v '^ *--' backend/src/main/resources/db/migration/V2__attachment_blobs.sql \
  | grep -n "record_id\|note_id\|device_id\|ref_count\|reference_count"      # nothing
grep -n "bytes" backend/src/main/kotlin/com/keepclone/backend/attachment/BlobsRepository.kt   # not in the listing statement
grep -n "attachment" backend/doc/slices/README.md   # the row, the edges, the ports
grep -c "attachment/blobs" backend/tool/smoke_test.py   # four or more
grep -n "attachment_blobs" doc/architecture/wire-contract.md   # the store is named as built
```

`cd backend && python3 tool/smoke_test.py` against a running stack is the
end-to-end check for the four calls. It belongs to no task's done gate -
`doc/toolbox.md` says why - so run it by hand and report what it said.

## Risks

- **The bounded read is the guarantee, not the `Content-Length`.** A client
  that sends a wrong or absent length, or a chunked body, must still be
  refused past the cap with nothing stored. What would show it: an upload
  that lies about its length.
- **Tomcat aborts an unswallowed body.** A refusal that never reaches the
  client as JSON looks to `F069` like a network failure and gets retried
  forever. What would show it: the oversized-upload check asserting on the
  response body, not only on the status.
- **Rail 3's lock is invisible at the call site.** A later reader may
  "simplify" `AccountSequence` into a plain read, or move the check outside
  the transaction, and nothing would fail. What would show it: the test
  that commits a push during a collect.
- **The dedup-hit refresh is a write on a table otherwise append-and-delete
  only.** It is deliberate, and the reason belongs in the migration's own
  comment where the next reader meets the column.
- **`bytea` through JVM heap.** Ten concurrent 10 MiB uploads is 100 MB of
  heap in the worst case; the container's default heap is what decides
  whether that is fine. ADR-0014 accepts the cost but names no number, and
  this task does not set one either - if it turns out to need one, that is
  a finding for `F035`, not a silent addition here.
- **A ninth slice is a registry change, and the pre-commit hook runs
  `cairn arch check`.** An unowned path or an unrecorded edge fails the
  commit rather than the build, which is late if the registry edit is left
  for last. It is step 8 for that reason.
