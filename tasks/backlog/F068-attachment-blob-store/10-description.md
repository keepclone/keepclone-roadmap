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
preparation session; what it settled for **this** part is:

```yaml
storage: >-
  `bytea` in Postgres, not a blob directory and not object storage. The
  self-hosted stack stays one container plus Postgres and the blob is
  transactional with its row. Accepted costs, named so nobody relitigates
  them by surprise: the blob passes through JVM heap in both directions,
  and it grows `pg_dump`. ADR-0014 permits either.

accounting:
  can: >-
    Per account, `sum(length(content_json))` over snapshots plus
    `sum(octet_length(...))` over blobs. Per record, grouped by
    `record_id`. Both are byte counts, not reads - blind, and exact.
  cannot: >-
    Per note *including its blobs*. That needs to know which hashes a note
    references, which only the client can see (ADR-0014 r4, ADR-0001). Do
    not add a column that would make it possible.
```

**`F027` is why the metrics belong here.** It builds the per-record half of
this endpoint and is described as small and self-contained; the blob table
is being built in this task anyway, and counting blobs afterwards means
touching the same endpoint twice. `F027` moves to v2 behind this task and
widens rather than being duplicated - it keeps its id because `F041` names
it. Quota *enforcement* is not in scope here and stays `F035`'s.

# Goal

Give the server the attachment table and the calls over it - store, fetch,
list and delete - so that a client can put an encrypted blob somewhere and
get it back by hash, and so that an account's true size is a figure the
server can state without reading anything.

# Acceptance Criteria

- An authenticated device can upload an opaque blob and receive its
  content address; uploading the same bytes twice stores one row.
- A device can download a blob by hash, and gets a 404 for one this
  account does not have.
- A device can list the hashes and byte sizes this account stores, which is
  what `F071` subtracts its reference set from.
- A device can delete a blob by hash. The call is refused for a blob
  younger than a configured grace window, and refused when the account's
  `last_seq` has moved past the `observed_seq` the caller names - the two
  rails `F071` depends on.
- Every call takes the account from the authenticated principal, and a
  device cannot reach another account's blob by naming its hash.
- An oversized upload is refused at the edge with the `{"error": "..."}`
  shape, without the blob being stored.
- The server never inspects blob bytes: nothing parses, transforms,
  indexes or logs them.
- `tool/smoke_test.py` covers each new endpoint, per the backend rules.
- `backend/doc/architecture.md` and its `persistence.md` and `api.md`
  describe the table and the calls; `doc/architecture/wire-contract.md`
  stops saying attachments are "designed, not built" for this half.

# Open Questions

- **Whether this is its own backend slice or lives in `sync/`.** ADR-0025
  has a slice own its tables and be reached by a named call. An attachment
  has a different key from a snapshot, no versions, no ordering and its own
  endpoints - which argues for its own slice - but it shares `push`'s
  account scoping and its advisory lock, which argues for `sync/`. This
  decides the directory, the registry entry in `backend/doc/slices/` and
  what `cairn arch check` will hold the code to.
- **The two cap values** - per blob, and whether an account-wide ceiling is
  set here at all or left entirely to `F035`.

# Evidence

- `doc/adr/0014-attachments-as-content-addressed-blobs.md` - the design,
  `built: none`
- `doc/adr/0025-backend-slices-own-their-tables.md` - what owning a table
  obliges
- `doc/architecture/wire-contract.md:122-129` - "Designed, not built"
- `backend/src/main/kotlin/com/keepclone/backend/sync/SnapshotsRepository.kt`
  - `maxSeq`, the advisory lock, and the `on conflict` idiom to match
- `F015` - the preparation session this was split out of
- `F027` - the metrics half, which this task's endpoint absorbs
