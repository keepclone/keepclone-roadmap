# Blind storage-metrics endpoint

# Abstract

Nobody can see what history costs

# Context

ADR-0016 sketches an endpoint returning count(*) and
sum(length(content_json)) per record - figures the server can compute
without reading anything. It blocks two surfaces: storage figures in the
label maintenance list, and any retention decision a user might make about
history. Small and self-contained.

# Goal

Build the endpoint ADR-0016 sketches: per-record snapshot count and total
content size, computed without the server reading anything, so both blocked
surfaces can be built on top of it.

# Acceptance Criteria

- An authenticated account can read per-record snapshot count and total
  content size.
- The figures are computed without the server reading any plaintext.
- backend/doc/architecture.md and ADR-0016 describe the endpoint as built.

# Evidence

- ADR-0016:38-46
- SyncController.kt
