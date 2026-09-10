# Blind storage-metrics endpoint

# Abstract

Nobody can see what history costs

# Context

ADR-0016 sketches an endpoint returning count(*) and
sum(length(content_json)) per record - figures the server can compute
without reading anything. It blocks two surfaces: storage figures in the
label maintenance list, and any retention decision a user might make about
history. Small and self-contained.

**Widened, and moved to v2, by `F015`'s split on 2026-09-10.** The
maintainer required a server-side account size so that quotas can be
enforced and a push or upload refused once a limit is reached, and `F068`
adds a second thing worth counting - attachment blobs, which is where an
account's bytes will actually go. Two consequences:

- **This endpoint answers the account total, not only per-record figures.**
  Both are blind: `sum(length(content_json))` over snapshots plus
  `sum(octet_length(...))` over blobs, grouped or not. Byte counts are not
  reads.
- **It runs after `F068` rather than in v4**, because the blob table is
  being built there anyway and counting blobs afterwards would mean
  touching this same endpoint twice.

What the server **cannot** answer, and no column should be added to make it
able to: the size of a note *including its blobs*. That needs to know which
hashes a note references, and only the client can see that (ADR-0014 r4,
ADR-0001). The client joins the two figures itself, charging a
deduplicated blob to every note referencing it - so per-note figures do not
sum to the account total, deliberately, and the surface rendering them says
so.

Quota *enforcement* is not in scope here. It stays `F035`'s, and it needs a
typed outbox hold reason that no task carries yet.

## What this task's own preparation settled

```yaml
where_the_total_lives: >-
  `account/`, at `GET /account/storage`. A quota is a fact about an account,
  so the slice that is the account owns the question. `attachment/` already
  imports `account/` for `AccountSequence`, so having `account/` import the
  two storing slices would close the package cycle ADR-0025 r1 exists to
  prevent. The ports are therefore **inverted**: `account/` declares what
  counts toward an account's size and `sync/` and `attachment/` implement
  it, so both arrows point at `account/` and nothing points into `sync/`.
  That widens ADR-0025's port idiom - every existing port is a class the
  provider publishes - and the change is intended and recorded there.

per_record_figures: >-
  They ride on `POST /sync/records:fetch`, as a `storage_by_record_id` map
  beside the snapshots, the way push already answers with
  `seq_by_client_change_id`. A per-record figure is metadata about a record
  the caller is already asking for, not a second API. `pull` does **not**
  carry it: a pull page holds many versions of one record, the group-by
  would land on the 5s loop, and echo suppression means a record only this
  device edits never arrives by pull at all - so the figure that mattered
  most would be the one that went stale.

how_the_bytes_are_counted: >-
  `content_bytes` becomes a stored generated column on `sync_snapshots`,
  maintained by Postgres, and the index over `(account_id, record_id)`
  covers it. Summing `octet_length(content_json)` at read time detoasts
  every row in the account - the exact cost `size_bytes` was denormalised
  onto `attachment_blobs` to avoid - and `F035` will run that sum on the
  write path. Push is untouched: a generated column cannot drift from the
  content it describes, and no statement that produces a figure names
  `content_json` or `bytes`.

deliberately_absent: >-
  No ranked "which records cost most" query - `F028` needs it to find
  retention candidates and is where its shape gets argued. No cap on how
  many record ids a fetch may name; that bound is `F035`'s. Key material is
  not counted: it is one row an account cannot work without, and refusing an
  account for its own keyring is not a quota.
```

# Goal

Build the endpoint ADR-0016 sketches, widened to what an account actually
stores: per-record snapshot count and content size, and the account's total
across snapshots and attachment blobs - all computed without the server
reading anything, so the blocked surfaces can be built on top of it and a
quota has a figure to enforce against.

# Acceptance Criteria

- `GET /account/storage` answers the authenticated account's snapshot count
  and bytes, blob count and bytes, and the total of the two - the figure a
  quota would be enforced against. The two are separate fields, so a user
  can tell which is growing.
- A device reaches only its own account's figures; another account's token
  answers about that account and nothing else.
- `POST /sync/records:fetch` answers, for each record it returns, that
  record's snapshot count and total content bytes. `POST /sync/pull` does
  not carry the field.
- The figures move by exactly what was stored: a push of known sizes and an
  upload of known sizes each move the total by their own size, and a purge
  moves it back.
- No plaintext is read to answer either call: no statement on a read path
  names `content_json` or `bytes`. The one place `content_json` is measured
  is the generated column's own definition, where Postgres counts a value it
  already holds - the same trade `size_bytes` already makes for blobs.
- `account/` declares the storage ports and imports neither `sync/` nor
  `attachment/`; `cairn arch check` reports no findings, and nothing points
  into `sync/`.
- `tool/smoke_test.py` covers the new endpoint and the new fetch field.
- ADR-0016 records the endpoint as built and ADR-0025 records the inverted
  port; `backend/doc/architecture.md` and its `api.md` and `persistence.md`
  describe the endpoint, the field and the generated column.

# Evidence

- ADR-0016:38-46 - the metrics and the surfaces sketched for them
- `doc/adr/0025-backend-slices-own-their-tables.md` - the port idiom this
  widens, and the cycle that forced the inversion
- `doc/adr/0014-attachments-as-content-addressed-blobs.md` r4, r8 - why a
  per-note figure including blobs is permanently a client-side join
- `backend/src/main/resources/db/migration/V2__attachment_blobs.sql` - the
  same denormalisation argued once already, for `size_bytes`
- `F068` - the blob table this counts, and the task this ran behind
- `F015` - the preparation session that widened this
- `F035` - where quota enforcement stays
- `F028`, `F041` - the surfaces this unblocks
