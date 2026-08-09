# Review conflict copies, and recover forks from history

# Abstract

A conflict copy exists but cannot be compared, merged or resolved

# Context

Re-scoped 2026-08-09. As written, this task reconstructed the LWW loser
from retained history after the fact, because nothing captured it at the
moment of loss. ADR-0027 changed the premise: the outbox gate (B010) now
detects the fork at that moment and keeps both sides automatically — the
pulled version stays the note, the local edit becomes a conflict copy
carrying `forkedFrom: {recordId, changeId}`, with its `parentChangeId`
naming the shared base. The copy is durable and synced before any UI
exists.

What B010 deliberately does not build is the resolution surface: the
copy appears as a labelled note, the notice says it exists, and that is
all. Comparing the two heads, merging by hand, or collapsing back to one
note is this task.

One sliver of the original scope survives unchanged: an *inbound* fork —
a version pushed by a client without the gate, detected as a non-head
parent on pull — is applied under seq order, and its overwritten side
exists only in retained history. Recovering that side as a copy is the
from-history reconstruction this task was first written for, now as the
defence-in-depth path rather than the mechanism.

Still no OT and no CRDTs: resolution is reading, choosing and trashing,
never merging operations.

# Goal

Give a conflict copy a review surface: show the two heads side by side
("yours" / "theirs", from `forkedFrom` and `parentChangeId`), offer keep
one (trash the other — undoable for the trash window), keep both, or
merge by hand; and reconstruct a copy from retained history when an
inbound fork is detected. Works on any device, since both sides are
ordinary synced notes.

# Acceptance Criteria

- From a conflict copy or its notice, the user reaches a comparison of
  the copy and the note it forked from, labelled with which is whose.
- Keep-one trashes the not-kept note through the ordinary trash
  (ADR-0013), so the choice is undoable for the retention window.
- Keep-both simply dismisses the conflict marking; merge-by-hand is
  editing with both visible — no automatic content merge exists.
- A dangling `forkedFrom` (original purged) degrades to showing the copy
  alone with an explanation, never an error.
- An inbound non-head-parent version (B010's logged anomaly) offers
  recovery: the superseded side is fetched from retained history and
  materialised as a conflict copy with `forkedFrom` set.
- The comparison works on a device other than the one that detected the
  fork.
- No OT, no CRDT, no server change.
- `fvm flutter analyze` clean, `fvm flutter test` green.

# Evidence

- `doc/adr/0027-fork-detection-and-resolution.md` — keep-both, the copy's
  fields, reference-not-copy history, the inbound anomaly.
- `B010` — creates the copies and logs the anomaly this task surfaces.
- `doc/adr/0016-snapshot-cadence-and-retention.md` — the retained history
  the recovery path reads.
- `doc/adr/0013-deletion-via-tombstone-and-purge.md` — trash as the undo
  layer under keep-one.
