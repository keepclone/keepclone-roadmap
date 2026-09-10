# Store an account's attachments as content-addressed blobs

# Abstract

ADR-0014's table and endpoints, and nothing stores a byte

# Context

ADR-0014 designs attachments as encrypted blobs addressed by the hash of
their **ciphertext**, keyed `(account_id, ciphertext_hash)`, in their own
table with their own endpoint. It is `built: none`. This is the server half,
and it is the foundation the rest of the attachment work stands on: `F069`
uploads to it, `F071` reclaims from it.

Split out of `F015` on 2026-09-10. That task holds the full record of the
preparation session; what it settled for **this** part is `bytea` in
Postgres rather than a blob directory or object storage - the self-hosted
stack stays one container plus Postgres and the blob is transactional with
its row, at the accepted cost of passing through JVM heap in both
directions and growing `pg_dump`.

## What this task's own preparation settled

```yaml
slice: >-
  Its own, `attachment/`, not a second table in `sync/`. ADR-0025 cuts on
  capability and has a slice hold the tables that answer for it; a blob has
  a different key, no versions, no ordering and its own URL space, and
  `sync/` is the log and the cursors over it. The one thing this slice
  needs from elsewhere is `accounts.last_seq` for rail 3, and that is
  `account/`'s table, so it arrives through one new published port rather
  than by reaching in. `sync/` keeps the property that nothing points into
  it.

addressing: >-
  The client names the address and the server verifies it:
  `PUT /attachment/blobs/{hash}`, a raw octet-stream body, refused with
  `hash_mismatch` when the bytes hash to something else. The client knows
  the hash before it uploads either way - ADR-0034 puts it in the note
  record - and a PUT to a known URL is idempotent by construction, which is
  what a lost ack needs. Hashing opaque bytes to check an address is a
  checksum over ciphertext, not a read of content.

caps: >-
  10 MiB per blob, refused before anything is stored. No account-wide
  ceiling here: enforcement is `F035`'s, and the figure it would enforce
  against is `F027`'s.

collection: >-
  A proposal rather than a call per hash. `POST /attachment/blobs:collect`
  carries `observed_seq` and a list of hashes, mirroring
  `/sync/snapshots:purge` - one transaction, one rail-3 check, and push's
  partial-refusal shape for what it kept. The grace window is **1h**,
  configurable per deployment, and an upload always makes a blob young: a
  dedup hit refreshes `created_at`, because attaching an image the account
  already holds is exactly the case rail 4 exists for and is otherwise the
  hole in it.

metrics: >-
  Not here. `F027` owns the storage-metrics endpoint and already runs
  behind this task; what this task hands it is the table to count. The list
  call here answers (hash, size) per blob a page at a time, which is
  `F071`'s stored set - not an account total.
```

## What the table may never learn

ADR-0014 r4 and r8 bound the shape of the table itself, not only what is
built on it:

```yaml
can: >-
  Per account, `sum(length(content_json))` over snapshots plus
  `sum(octet_length(...))` over blobs. Per record, grouped by `record_id`.
  Both are byte counts, not reads - blind, and exact.
cannot: >-
  Per note *including its blobs*. That needs to know which hashes a note
  references, which only the client can see (ADR-0014 r4, ADR-0001). No
  column may be added that would make it possible - not a record id, not a
  reference count, not a device id.
```

# Goal

Give the server the attachment table and the calls over it - store, fetch,
list and collect - so that a client can put an encrypted blob somewhere and
get it back by hash, and so that `F071` has both halves of what only the
server can give it: the stored set to subtract a reference set from, and
the two rails that stop a live blob being deleted.

# Acceptance Criteria

- An authenticated device stores an opaque blob under an address it names,
  and uploading the same bytes twice leaves one row.
- An upload whose bytes hash to something other than the address it names
  is refused and stores nothing.
- A device downloads a blob by hash and gets the same bytes back. A hash
  this account does not have answers 404 with a code, which is what tells
  `F069` to re-upload rather than to retry.
- A device lists `(hash, size)` for the account, a page at a time, which is
  what `F071` subtracts its reference set from.
- A device proposes a set of hashes for collection against the `seq` it
  observed. The whole proposal is refused when the account's `last_seq` has
  moved since; a blob younger than the configured grace window survives it
  and is named in the answer as kept.
- An upload of bytes the account already stores refreshes that blob's age,
  so the grace window protects it again.
- Every call takes the account from the authenticated principal, and a
  device cannot reach another account's blob by naming its hash.
- An oversized upload is refused with the `{"error": "..."}` shape, without
  the blob being stored.
- The server never inspects blob bytes: nothing parses, transforms, indexes
  or logs them, and the only thing computed over them is the hash that
  checks the address.
- The table carries no column that could attribute a blob to a note or a
  record.
- `attachment/` is a slice in `backend/doc/slices/` with its page, its
  ownership and its edges, and `cairn arch check` reports no findings.
- `tool/smoke_test.py` covers each new endpoint, per the backend rules.
- `backend/doc/architecture.md` and its `persistence.md` and `api.md`
  describe the table and the calls; `doc/architecture/wire-contract.md`
  stops calling the server half designed-not-built.

# Evidence

- `doc/adr/0014-attachments-as-content-addressed-blobs.md` - the design,
  `built: none`; r4 and r8 are what bound the table's shape
- `doc/adr/0025-backend-slices-own-their-tables.md` - what owning a table
  obliges, and what a port is on this side
- `doc/adr/0034-attachments-are-a-list-on-the-note-record.md` - why the
  client holds the hash before it uploads
- `doc/architecture/wire-contract.md:122-129` - "Designed, not built"
- `backend/src/main/kotlin/com/keepclone/backend/sync/SnapshotsRepository.kt`
  - the `on conflict` idiom and the keyset scan to match
- `backend/src/main/kotlin/com/keepclone/backend/account/KeyMaterialService.kt:134`
  - `account/` already reads `lastSeq`; the new port is beside it
- `F015` - the preparation session this was split out of
- `F027` - the metrics endpoint, which runs behind this and counts its table
- `F071` - what the list call and the two rails are for
