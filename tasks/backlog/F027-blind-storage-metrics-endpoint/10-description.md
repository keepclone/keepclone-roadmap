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

# Goal

Build the endpoint ADR-0016 sketches, widened to what an account actually
stores: per-record snapshot count and content size, and the account's total
across snapshots and attachment blobs - all computed without the server
reading anything, so the blocked surfaces can be built on top of it and a
quota has a figure to enforce against.

# Acceptance Criteria

- An authenticated account can read per-record snapshot count and total
  content size.
- It can read the account's total stored size, counting snapshot content
  and attachment blobs together - the figure a quota would be enforced
  against.
- The figures are computed without the server reading any plaintext.
- The response distinguishes snapshot bytes from blob bytes, so a user can
  tell which of the two is growing.
- backend/doc/architecture.md and ADR-0016 describe the endpoint as built.

# Evidence

- ADR-0016:38-46
- SyncController.kt
- `F068` - the blob table this counts, and the task this now runs behind
- `F015` - the preparation session that widened this
- `F035` - where quota enforcement stays
