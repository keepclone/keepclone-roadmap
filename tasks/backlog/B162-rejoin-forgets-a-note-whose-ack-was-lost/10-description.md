# Forget on rejoin a note the server stored though its ack never came

# Abstract

`B158` makes a rejoining device forget the notes the account deleted
while it was away, once their tombstones were collected: a note this
device knows was stored (`delivered_version` set) that the drained
re-read from zero no longer names is gone. A note made here whose push
the server stored, but whose ack was lost before the device signed out,
has no `delivered_version`. To the reconciliation it looks like a note
made here and never sent, so it is kept and pushed; if the account
deleted it meanwhile and the tombstone was collected, the push stores
it again under the purged id and the deleted note comes back on every
device. The old Dart client had the same gap.

# Context

Found in `B158`'s preparation, 2026-09-26 (its `30-plan.md`, Risks):
"A note whose ack was lost before the sign-out has no
`delivered_version` though the server stored it; if it is then purged
and collected, it pushes and comes back. The old client had the same
gap (heads from applies and acks). Filed as a finding, not fixed
here; shows as a stored row under a purged id."

## The path, at 2ad2b39b (before B158 lands)

```yaml
core/crates/keepclone-sync/src/rejoin.rs:
  22-33     rejoin: cursor 0, last_pull_at None, SignedOut -> Ok;
            nothing stored is touched (B158 adds the marks here)
core/crates/keepclone-sync/src/apply.rs:
  531-545   advance_versions: an import sets delivered_version only
            when no outbox row of the record is left
  551-556   retire: an outbox row the server stored (its ack) sets
            delivered_version = the row's exported_version
core/crates/keepclone-sync/src/push.rs:
  144-152   the ack is read and record_ack retires the rows it names;
            no ack, no retire, the row stays owed
core/crates/keepclone-sync/src/store.rs:
  45        RecordRow.delivered_version: Option<Vec<u8>>
B158's plan, "The questions the brief asked", 1:
  judged by absence only: notes with delivered_version set, not
  tombstoned, that the drained re-read did not name. "A note made here
  and never stored has no delivered_version, nor does a copy a fork
  made: both push."
```

So the two cases the reconciliation cannot tell apart are "never
stored" and "stored, ack lost". Both have an owed outbox row and no
`delivered_version`.

## The old client

`frontend/lib/sync/domain/rejoin_reconciler.dart` judged absence over
`record_heads`, which it wrote from applies and acks — the same two
sources, so the same gap (as `B158`'s plan reads it).

## Open questions

- What can tell "stored, ack lost" from "never stored" on this device?
  The owed outbox row still carries its `client_change_id`; whether the
  server's replay of a push it already stored (the idempotent answer)
  survives the purge of that record is not read here, and decides
  whether the push itself can say so.
- Is the answer a refusal on the server (a push under a purged id,
  from a device whose cursor predates the purge) rather than a
  judgement on the device? That would be a wire change and a backend
  half, and ADR-0001 still holds (ids and sequence, no content).
- How often it happens: it needs a push stored with its ack lost, then
  a sign-out before any later pass retires the row, then the note
  deleted elsewhere and its tombstone collected (ADR-0003's horizon)
  before the rejoin. Rare, and permanent when it happens.

## Milestone

v2.1. The old client had the same gap, so version 1 loses nothing it
had; the case needs a lost ack, a sign-out and a collected tombstone in
that order.

# Goal

A note the account deleted while this device was away does not come
back on rejoin because this device never heard that its last push was
stored.

# Acceptance Criteria

- A core test against the fake server: a note pushed and stored with
  the ack dropped, the device signed out, the note deleted elsewhere
  and its tombstone collected, then the rejoin and a drained re-read;
  the note is forgotten (with `B158`'s copy rule for an owed edit),
  not pushed. It fails on `B158` as landed.
- A note made here and never stored still pushes after a rejoin.
  Tested.
- The page that describes the rejoin reconciliation once `B158` has
  landed (`doc/architecture/deletion.md` or
  `core/doc/architecture/account.md` today) says how the two are told
  apart.
- If the answer needs the server, the task gains its backend half and
  the wire change is recorded where the wire contract lives.
- The core gates are clean.

# Evidence

- `B158`'s `30-plan.md`, Risks, first item, and "The questions the
  brief asked", 1.
- The lines above, read at 2ad2b39b; not reproduced.
