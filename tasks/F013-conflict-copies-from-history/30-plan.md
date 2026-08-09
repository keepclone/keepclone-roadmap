# Analysis

Pure client UI over data B010 guarantees exists, plus one recovery path
reading retained history. v2, after the v1 mechanics have landed and
stabilised. The plan will want refreshing against B010's real shapes
before execution — the copy's title convention and the anomaly log's
form are B010 implementation details this plan anticipates.

# Implementation Strategy

Marker and index first (derivable state), then the review screen with
its three actions on top of existing note operations (trash, open
editor), then the inbound recovery path, which is the only new sync-layer
touch.

# Files to Modify

- `notes/` presentation — card marker, review screen, actions.
- a small local index over payload `forkedFrom` (notes domain).
- `sync/` — recovery: fetch superseded snapshot, decrypt, materialise
  with `forkedFrom` (reuses B010's copy construction).
- tests: widget tests for review; engine test for recovery.

# Task Checklist

- [ ] Copies carry a visible marker; review reachable from card and
      notice.
- [ ] Side-by-side with keep-one (trash), keep-both, edit.
- [ ] Dangling `forkedFrom` degrades with an explanation.
- [ ] Inbound anomaly → recover-from-history → same review.
- [ ] `fvm flutter analyze` / `fvm flutter test` green.

# Risks

- **B010 shape drift.** The copy title convention and anomaly log format
  are assumptions until B010 merges; refresh this plan then.
- **History fetch semantics**: recovering the superseded version needs
  the *predecessor* of the anomalous seq, which `records:fetch` (newest)
  does not serve directly — the recovery may need a paged pull from
  before that seq. Contained in the recovery function; decide there.
