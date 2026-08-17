# Cap snapshot content size

# Abstract

One blob is capped, the unbounded one is not

# Context

StoreKeyMaterialRequest.materialJson carries @Size(max = 16384) with a
comment about refusing free storage, while SnapshotDto.contentJson - one row
per version, unlimited versions per record - carries only @NotBlank.
ADR-0011 reasons in terms of ~43 KB for a note at Keep's ~20k character
limit, so a 1 MiB ceiling refuses nothing legitimate.

# Goal

Cap it and document the number, or state in ADR-0012 why snapshots are
deliberately unbounded.

# Acceptance Criteria

- SnapshotDto.contentJson carries a size cap, with the number argued rather
  than picked.
- An oversized snapshot is refused with a clear 400.
- Just-under and just-over are both tested.
- The ceiling is documented in backend/doc/architecture.md and ADR-0012, or
  the ADR states why snapshots stay unbounded.

# Evidence

- architecture-and-drift-review.md B7
- AuthDtos.kt:60-87
- SyncDtos.kt:41-54
- ADR-0011
