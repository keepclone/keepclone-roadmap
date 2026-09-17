# Make every record a CRDT document over the core's sync: notes, labels, settings, devices

# Abstract

Over F101's engine, labels, settings and devices become Loro maps with
their entry meaning and bootstrap, and notes sync as F097's document with
a checkpoint rule, a ninety-day horizon, a checkpoint cut there and a copy
for a device behind it.

# Context

ADR-0040 keeps the blind, linear, append-only log and changes what a row
is: the encrypted delta since this device's last push, or a checkpoint
(the full state) when the policy says so. ADR-0041 pads every payload.

**Re-scoped on 2026-09-17.** This task used to carry the whole of it,
server and core. It is now two: F101 builds the engine and the wire
(`kind`, pull as the newest checkpoint and its tail, retention and
compaction bounded by the covered position, no compare-and-swap, the
padded envelope, outbox, cadence, gate, quarantine, the ports and the
facade), proven live on a settings record that is a plain map. This task
puts the record types on it. **Every record is a CRDT document**, the
maintainer's decision of 2026-09-17 ("if we switch to CRDT we should do
it fully"): labels, settings and device names, hand-merged per entry by
the Dart client (`doc/architecture/account-records.md`), become Loro maps
whose merge is the CRDT's, so there is one sync path. This contradicts
ADR-0040 r8 and ADR-0018 as they stood; F101 revises both, and this task
sets what is built.

The entry meaning stays as it is, as values in the map: a label entry is
`active(name)`, `trashed(name)`, `merged(<id>)` or `purged`, so an id
always resolves; settings point at the labels and devices records, carry
`trash_window_days` and `snapshot_cadence_seconds`, and
`recovery_kit_saved` converges because nothing ever writes false; the
settings id is derived for bootstrap. The horizon is a note's alone: an
account record's checkpoint carries its whole history (they are tiny),
so an account record never forks.

**A checkpoint keeps history back to the horizon** (settled 2026-09-16,
from what F097 found and tested). A device opened from a checkpoint
without history refuses a delta written against a version before it: the
core's document reports `BehindCheckpoint` and applies nothing. A
checkpoint carrying no history would turn every device a few edits behind
into a fork, where ADR-0040 means only a device behind the ninety-day
horizon to fork. The note checkpoint is cut at the horizon, and the
document crate gains the export that places it. F097's measurement bounds
the cost (`doc/adr/0039-a-note-is-a-crdt-document-of-our-own/state-size.md`).

**The stale device makes the copy.** Loro refuses a delta that depends on
history before the receiver's cut, so a device back after more than the
horizon pulls first (pull before push, F101), fails to import the note's
checkpoint, keeps its local state as a copy carrying `forked_from`, resets
the note to the server's state, and pushes the copy. The user is told,
never asked (ADR-0027's keep-both, now for this one case).

**The convergence table's reorder row** (ADR-0039 as revised 2026-09-17):
a drag rewrites ranks, never text; two devices dragging different lines
keep both moves, the same item dragged on both comes out once, and an
edit made to it on the other device stays with it. Its live test asserts
one copy.

**The document's post-import repair is a local change.** The untick a
session writes after an import (`core/doc/architecture/document.md`, "A
write the session makes on its own has to be kept out of undo") is
committed outside undo but is still this device's edit, and is pushed.

**Decisions taken in preparation.** *Maintainer*: every record a document
and the two-task cut (2026-09-17); the Dart client may stop syncing until
F100 and no format generation moves. *Orchestrator*: **a checkpoint is
written when the padded bytes of the deltas pushed since a record's last
checkpoint reach that checkpoint's own padded size** — one rule for every
record, answering "every N deltas or a ratio"; the horizon is a
ninety-day constant in the core, not an account setting and not shown,
answering where it is configured; retention is a count of three
checkpoints (F101), answering count or time; padding covers every record
(F101); `kind` travels beside the record id (F101), so no format
generation carries it; the first plan claim is that a device with full
history imports a checkpoint cut at the horizon. *Preparation* (open to
veto): commit timestamps come from the Clock port, so a test can age a
device; a device replaces its own stored note by its horizon checkpoint
when it writes one, which is the client's compaction of deleted content
(ADR-0040 r6); when two devices each created the labels (or devices)
record and the settings pointer settles on one, the device holding the
other copies its entries into the winner and deletes its own; concurrent
writes to one label entry resolve by Loro's order (Lamport clock, then
peer), where the Dart client compared `updated_at`; the facade gains what
the live tests drive and no more, and F099 may reshape it. F088 (delete a
note's history) meets retention as a purge of checkpoints the device names
and is its own question.

# Goal

Two devices editing one note offline converge when both come back, with
nothing refused and no copy made; a note open on both shows the other's
edits after a pass; labels created or renamed on two devices converge;
a fresh device finds the account through the settings record; a device
behind the horizon gets a copy and a notice, and nothing else forks.

# Acceptance Criteria

- A device holding a note's full history imports a checkpoint cut at the
  horizon, and a delta from inside the horizon still merges into a
  document opened from it (document crate tests).
- A checkpoint is written exactly when the rule says, for a note and for
  an account record (engine tests on the fake).
- Live, through the facade against a backend of this branch, each row of
  the convergence table in `doc/design-notes/2026-09-16-one-core-thin-shells.md`
  passes: a pin while typing keeps both; lines added on one and a line
  edited on the other merge; the same line typed on both keeps both
  insertions in one order; a note open on both shows the other's typing
  after a pass; the same checklist item dragged on both devices comes out
  once, and different items dragged keep both moves.
- Live: labels created concurrently with different names both survive,
  with the same name resolve to one active label; a label renamed on two
  devices reads one name on both; a device rename reaches the other.
- Live: a device whose clock-aged edit depends on history behind the
  horizon produces a copy carrying `forked_from` and a notice, its note
  reads the server's state, and a device merely behind within the horizon
  merges with no copy.
- A fresh device reaches the labels and devices records through the
  derived settings id before it pulls the rest.
- A post-import repair on one device reaches the other.
- `doc/architecture/records.md`, `account-records.md` and `sync-loop.md`'s
  forks describe records as documents; `core/doc/architecture/sync.md`
  and `document.md`'s sync surface describe the horizon checkpoint;
  ADR-0039 and ADR-0040 say what is built; `cairn adr check` is clean.

# Evidence

- ADR-0040, ADR-0041; ADR-0018, ADR-0027, ADR-0039 as revised
- `doc/design-notes/2026-09-16-one-core-thin-shells.md`, fork 5 and its
  table
- `doc/design-notes/2026-09-07-crdt-assessment.md`, "A CRDT does not need a
  fork-tolerant wire"
- `core/doc/architecture/document.md`, "A document opened from a checkpoint
  refuses a delta from before it"
- F101, which this depends on
