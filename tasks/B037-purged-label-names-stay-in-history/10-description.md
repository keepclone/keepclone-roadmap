# Let deleting a label for good remove its name from the account's history

# Abstract

An account record keeps its whole CRDT history, so a purged or renamed
label's old name stays readable to the account forever.

# Context

F098 made every record a CRDT document. A note's checkpoint and local
history are cut at the ninety-day horizon; an account record's are not,
so it never forks. Found at the end of F098: purging a label writes a
`purged` marker, but the label's name stays in the labels record's
history, encrypted on the server and readable to anyone holding the
account's keys. `doc/security.md` states that residual now ("A deleted
label leaves a marker, and its name stays in the record's history"),
while ADR-0018 already promises the opposite — "the name is gone from the
server, from every device and from history". This task makes the code
keep that promise.

"Delete for good" promises the name is gone. The same holds for an old
name after a rename, and for a device name.

**Where a name lives today**: every checkpoint of the labels record the
server retains (three), every delta of it still stored, the record's
document on each device, that device's sealed outbox and quarantine
rows, and a labels record the settings pointer stopped pointing at,
which F098 left on the server unread.

Preparation settled the design; `30-plan.md`'s Implementation Strategy
carries it and names the defaults the maintainer may veto. In one line:
**the write that removes a name cuts the record's history** — the
checkpoint that follows carries the state alone, its push is marked
`cuts_history` so the server keeps it as the record's only checkpoint,
and every device rebuilds the record from it, replaying the changes the
cut does not hold. A purge also becomes final, so a rename made
concurrently on another device cannot bring the label back.

# Goal

After a label is deleted for good, no copy of its name remains in any
record the account stores, on the server or on a device — and the same
for a label's old name after a rename, and for a device's.

# Acceptance Criteria

- A purged label's name is absent from every stored row of the labels
  record on the server (its checkpoints and its deltas) and from the
  record as each device stores it, after the next sync. The check that
  proves it also catches the name in a record that was not cut, so it
  cannot pass vacuously.
- Renaming a label, and renaming a device, remove the old name the same
  way.
- A device holding label edits made before the cut keeps them: after it
  syncs, those edits are in the account, and a change another device made
  that this one never touched is not undone by the rebuild.
- A purge is final: a rename of that label on another device that had not
  seen the purge leaves the label purged on both devices, and its name
  nowhere.
- The server keeps exactly one checkpoint of a record whose push carried
  `cuts_history`, deletes that record's deltas at or below the push's
  position, and refuses `cuts_history` on a delta.
- A labels or devices record the settings do not point at is merged into
  the one they do and then deleted from the account, rather than left on
  the server unread.
- `doc/security.md` no longer lists the residual; ADR-0040, ADR-0018 and
  the architecture pages describe the cut; `cairn adr check` is clean.
- Live, against a backend of this branch: a label deleted for good on one
  device leaves no copy of its name on the other after a pass.

# Evidence

- F098's `50-result.md`, Follow-up; its `40-log.md`, Phase C
- `doc/security.md`, "A deleted label leaves a marker"
- ADR-0018, "Deleting a label": `purged` means the name is gone from the
  server, from every device and from history
- ADR-0040, "Every record is a document": an account record's checkpoint
  carries its whole history
