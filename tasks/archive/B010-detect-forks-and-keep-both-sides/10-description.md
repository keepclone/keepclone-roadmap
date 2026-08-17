# Detect concurrent-edit forks at the outbox and keep both sides

# Abstract

A concurrent edit silently overwrites, and the pusher diverges

# Context

Pull-before-push does not protect the outbox: a queued snapshot is frozen
at flush time, and a pull landing afterwards updates the domain tables but
not the frozen row. Device D1 edits offline; device D2 edits the same note
later and syncs. D1 reconnects, pulls D2's version (its screen now shows
it), then pushes its frozen older edit, which becomes newest everywhere
else. The contiguous-cursor skip means D1 never re-applies its own push:
D1 shows one version, every other device the other, until the next edit
from anywhere. The pushing device disagrees with its own push.

ADR-0027 decides the fix: every snapshot carries `parentChangeId` (the
`client_change_id` of the version the edit was based on) inside the
payload; a queued row whose parent is neither an own queued change id nor
the record's current head is a fork and must not push. Resolution is per
kind — notes keep both (the pulled version stays the note, the local edit
becomes a conflict copy with `forkedFrom`, history referenced rather than
copied), labels and devices re-assemble at push time, settings proceeds.

# Goal

Implement ADR-0027: stamp the causal parent, track each record's current
head, detect forks before push, and resolve them per kind through the
T015 registry — so no stale-based snapshot ever pushes as a record's
newest version and no concurrent edit is silently lost.

# Acceptance Criteria

- Every assembled payload carries `parentChangeId`; a record's first
  version carries none. Chained offline edits of one record on one device
  are linear, not a conflict.
- The client tracks the current head (seq and change id) per record for
  all kinds, extending the tracking that exists for purge bookkeeping.
- Pull exposes `client_change_id` per row (additive DTO field, both
  sides), so parents map to versions.
- A queued note row whose parent is stale resolves keep-both: the pulled
  version remains the note; the frozen payload materializes as a new
  record with fresh id, no parent, `forkedFrom: {recordId, changeId}`,
  and a title marking it a conflict copy. The copy syncs as an ordinary
  note. The user is notified without a modal.
- A forked labels or devices row is superseded by re-assembly instead of
  pushed; a forked settings row proceeds.
- The stale row is never pushed as the original record's newest version.
- The D1/D2 scenario above, driven as a test, converges: both contents
  survive, all devices agree on the note and on the copy.
- Inbound defence: a pulled version whose parent is not the head it
  supersedes is applied (seq order still rules) and the anomaly is logged.
- `fvm flutter analyze` clean, `fvm flutter test` green, backend tests
  green.

# Evidence

- `doc/adr/0027-fork-detection-and-resolution.md` — the decision, argued
  with the user 2026-08-09.
- `frontend/lib/sync/domain/sync_engine.dart:134-171` — push of frozen
  rows, contiguous-cursor skip.
- `frontend/lib/sync/data/sync_repository.dart:241` —
  `trackServerVersion`, the head tracking to generalize.
- `doc/adr/0002-notes-sync-as-whole-snapshots.md` — the cost this retires
  (2026-08-09 revision).
