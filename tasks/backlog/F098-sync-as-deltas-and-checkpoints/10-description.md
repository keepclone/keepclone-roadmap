# Sync notes as encrypted deltas with checkpoints, padded

# Abstract

A note's rows become encrypted CRDT deltas and checkpoints, padded; the
server gains a `kind`, a fetch shape and a compaction.

# Context

ADR-0040 keeps the blind, linear, append-only log and changes what a
note's row is: the encrypted delta since this device's last push, or a
checkpoint (the full state) when the policy says so. ADR-0041 pads every
note payload to a 512-byte floor and Padmé above it, because a delta's
length would otherwise say what kind of edit it was.

The core's half, in the sync crate, on the outbox and cadence the Dart
client already has (ADR-0016, ADR-0021): export a delta from the document
since the last pushed version vector; write checkpoints by policy; import
on pull, holding a delta whose dependency has not arrived and quarantining
one that never can be applied (ADR-0024); no compare-and-swap for notes;
the horizon fallback, where a device whose delta depends on compacted
history forks into the keep-both path of ADR-0027 (copy, `forked_from`,
the user told, never asked); compaction of deleted content before the
horizon, ninety days by default. Labels, settings and device names stay
plain last-writer-wins records.

The server's half, small: a `kind` column on the log row (checkpoint or
delta), a fetch that answers with the latest checkpoint and the tail
after it, retention that keeps checkpoints to a depth and compacts deltas
behind the newest retained one, and nothing else. The backend still reads
no content.

**A checkpoint keeps history back to the horizon** (settled 2026-09-16,
from what F097 found and tested). A device opened from a checkpoint
without history refuses a delta written against a version before it:
the core's document reports `BehindCheckpoint` and applies nothing. So a
checkpoint carrying no history would turn every device that is merely a
few edits behind into a fork, where ADR-0040 means only a device behind
the ninety-day horizon to fork. The checkpoint this task writes is cut at
the horizon, not at the current version, and the core's document gains
the export that places it (F097 kept `export_checkpoint()` at the current
frontier and left that argument here). F097's first-pass measurement
bounds the cost: a checkpoint without history was 1.4 times the body's
UTF-8 and one with a whole five-session history 3.1 times, measured on
the block model; F097 re-measures on the one-text body and
`doc/adr/0039-a-note-is-a-crdt-document-of-our-own/state-size.md` carries
the current numbers.

**The convergence table's reorder row changed meaning.** ADR-0039, as
revised on 2026-09-17, orders a checklist by a rank on each line, and a
drag rewrites ranks, never text: two devices dragging different lines
keep both moves, the same item dragged on both comes out once, and an
edit made to it on the other device stays with it, as in Keep. A live
test of that row asserts one copy. (The 2026-09-16 revision made the
drag a cut and reinsert whose duplicate was accepted; F097's review
withdrew it.)

The wire contract test in `frontend/test_live/` and
`backend/tool/smoke_test.py` are the checks that both sides agree, and
both change with this task. `doc/architecture/records.md`,
`wire-contract.md`, `sync-loop.md` and `history.md` describe the old rows
and are rewritten here.

## Open questions

- The checkpoint policy's numbers: every N deltas, or when the tail
  exceeds a ratio of the checkpoint's size. Whichever, one rule.
- The horizon: ninety days is the maintainer's default; where it is
  configured (account setting, as the cadence is) and whether it is
  visible.
- Whether labels and settings rows, single checkpoints of their own, are
  padded under the same rule (ADR-0041 says every *note* payload).
- The format generation under ADR-0026 that carries `kind` and the
  padding, and the reader ladder's answer for a row it cannot strip.
- Whether the server's retention depth is a count of checkpoints or a
  time, and what F088 (delete a note's history) means against it.

# Goal

Two devices editing one note offline converge when both come back, with
nothing refused and no copy made; a note open on both shows the other's
edits live; a device behind the horizon gets a copy and a notice; a fresh
device fetches one checkpoint and a tail; the server sees `kind`, padded
lengths and nothing else.

# Acceptance Criteria

- Every row of the convergence table in the 2026-09-16 design note passes
  as a live test against a backend of this branch.
- A delta below the floor has one ciphertext length whatever the edit; a
  conformance vector pins the floor and the Padmé buckets and both
  bindings pass it.
- A device whose delta depends on history behind the horizon produces a
  copy carrying `forked_from`, and nothing else forks.
- The server compacts deltas behind a retained checkpoint and refuses to
  drop a record's newest row; a fresh device's fetch returns one
  checkpoint and its tail.
- `doc/architecture/` describes rows as deltas and checkpoints where it
  described snapshots; `doc/security.md` and `doc/encryption.md` say what a
  padded length tells the server; ADR-0040 and ADR-0041 move from `none`.

# Evidence

- ADR-0040, ADR-0041; ADR-0016, ADR-0027, ADR-0028 as revised
- `doc/design-notes/2026-09-16-one-core-thin-shells.md`, fork 5
- `doc/design-notes/2026-09-07-crdt-assessment.md`, "A CRDT does not need a
  fork-tolerant wire" and the retention tension it left open
