# Make the outgoing queue an honest outbox and rename the purge ledger

# Abstract

Unbounded local growth, contradicted invariant

# Context

`record_snapshots` claims an invariant it does not hold and nothing relies
on. The table doc and the component doc both say rows are never deleted,
only marked `synced` — "a durable log, not a transient outbox". In practice:

- `_forget` already deletes rows, so the invariant is false as written.
- Every reader filters `synced = false`. No code path anywhere reads a
  synced row, so they are write-only ballast that grows without bound.

The table is carrying three responsibilities at once — an outbox (`synced`),
an aspirational local history (never delete), and a content store — and only
the first has a caller.

Next to it sits `record_versions`, a different thing wearing a confusingly
similar name. It holds no content: `(recordId, seq)` rows saying "this
server-side version is owed a delete", written only for kinds where
`keepsOnlyNewestVersion` holds, and removed the moment the purge succeeds.
It is a purge ledger, not a second snapshot store.

## The decision

**The outgoing queue is an outbox. Rows are deleted on ack.** The reason is
that the alternative has no reader and no requirement behind it:

- **No documented rationale exists for keeping rows.** The claim appears in
  exactly two places, both bare assertions with no "why": the table doc
  comment and `frontend/doc/architecture.md`. No ADR mentions it.
  `git log -S "durable log"` reaches only the initial import, so there is no
  earlier reasoning that was lost.
- **An accepted ADR already says the opposite.** ADR-0021 states "The
  outgoing queue is already an **outbox**", and `doc/architecture.md`
  agrees. Only the frontend component doc dissents. This task does not
  overturn a decision; it makes the component doc agree with one already
  recorded.
- **A local mirror of the server log is not a requirement, and is not
  reachable anyway.** ADR-0016 puts note history on the *server*. And the
  protocol has no deletion propagation at version granularity —
  `purgeSnapshots` deletes rows without writing a tombstone, while pull is a
  forward-only cursor scan — so a device that pulled a seq before another
  device purged it keeps that row forever. A local table could never
  converge on the server's row set. The materialized tables are the mirror
  that matters, and an enrolling client must decrypt the full history
  client-side to build them regardless.
- **The durable-log alternative is not implementable as it was framed.**
  Its retention rule — "drop synced rows below the persisted cursor" — has
  no meaning on this table: queue rows carry no `seq`. Adopting it would
  mean adding a column purely to enable a rule serving no reader.

Deleting on ack is safe: `markSynced` runs after the push ack, a lost ack
leaves the row queued, and the server dedupes the resend on
`client_change_id`. It also makes the `synced` column dead — every remaining
row is unsent by construction — so the column goes with it.

## Scope extension: rename the purge ledger

Settling what the queue is only half-fixes the confusion, because
`record_snapshots` and `record_versions` still read as siblings in one
scheme. The sync domain keeps two tables, each named for its
responsibility:

| Responsibility | Table |
| --- | --- |
| What this device owes the server | `record_snapshots` (the outbox) |
| What this device owes the server a delete of | `PendingSnapshotPurges` |

With the accessors named after the job rather than the shape:

| Now | Becomes |
| --- | --- |
| `RecordVersions` / `RecordVersionRow` | `PendingSnapshotPurges` / `PendingSnapshotPurgeRow` |
| `rememberVersion(recordId, seq)` | `trackServerVersion(recordId, seq)` |
| `supersededVersions()` | `purgeableSeqs()` |
| `forgetVersions(seqs)` | `forgetPurgedSeqs(seqs)` |
| `SnapshotRecord` | `QueuedSnapshot` |

`SnapshotRecord` is in scope for the same reason. "Record" already names the
thing `recordId` identifies (ADR-0018), so `SnapshotRecord` collides with
it, and it is the table name's own words reversed: `RecordSnapshots` means
snapshots of records, `SnapshotRecord` means something else. `QueuedSnapshot`
also restores a symmetry its own file already implies — `QueuedSnapshot`
carries a `localId` and is the one still here, `RemoteSnapshot` carries a
`seq` and is the one that came from the server. The word survives this
task: *outbox* names the table's pattern, *queued* names a row's state, so
the type agrees with the `queuedSnapshots()` accessor that returns it.

`RecordKind.keepsOnlyNewestVersion` keeps its name: there "version" means
how many versions the server retains for that kind, which is the correct
word and does not collide.

The ledger write is `trackServerVersion` rather than `trackPushedSnapshot`,
which this task first proposed. The method has two callers and only one of
them pushed: the *pull* path records a version a sibling wrote, and that
caller is load-bearing rather than incidental. Purging a superseded version
needs the predecessor's `seq`, and a pull is the only way a device learns a
`seq` it did not write itself — without it, a version another device pushed
would sit on the server until that device happened to push again. The name
has to cover both callers, and what they have in common is the server, not
a push.

## Previously considered

The task originally left the choice open. Both options are recorded so the
rejected one keeps its reasoning:

- **Durable log** — keep rows, document the `_forget` purge exception, and
  add a retention rule dropping synced rows below the persisted cursor.
  Rejected: no reader, no requirement, and not implementable without adding
  a `seq` column to the queue.
- **Outbox** — delete on ack, remove the durable-log language. Chosen.

# Goal

Make `record_snapshots` an outbox that deletes on ack, so no queue row
outlives its delivery, and rename the purge ledger and its accessors after
what they do. Leave the code and both architecture docs agreeing.

# Acceptance Criteria

- Queue rows are deleted once the push is acked; no row survives delivery.
- The `synced` column is gone, along with every filter on it.
- `_forget` still removes a purged note's queued rows, and the reason — a
  pending push would resurrect the note — is stated where it happens.
- `RecordVersions` is renamed to `PendingSnapshotPurges`, with
  `trackServerVersion`, `purgeableSeqs` and `forgetPurgedSeqs` replacing
  `rememberVersion`, `supersededVersions` and `forgetVersions`.
- `SnapshotRecord` is renamed to `QueuedSnapshot`, leaving it and
  `RemoteSnapshot` named for the two directions they travel.
- `frontend/doc/architecture.md` no longer calls the queue a durable log,
  and states the outbox rule with the reason beside it.
- Both tables' doc comments say which responsibility each holds and how the
  two differ, so the names stop reading as siblings.
- A test covers a row crossing the ack boundary — queued before, absent
  after — and one covers a push whose ack was lost being replayed without
  duplicating work.
- A test covers the pull-side ledger write: a version another device pushed
  is purged once this device replaces it, which no single-device test can
  reach.
- `fvm flutter analyze` is clean and `fvm flutter test` passes.

# Evidence

- `frontend/lib/sync/data/record_snapshots_table.dart:12-13` — the claim.
- `frontend/doc/architecture.md:201-202` — the same claim, no reason.
- `frontend/lib/sync/data/sync_repository.dart:283-285` — `_forget`
  deletes, contradicting the claim.
- `frontend/lib/sync/data/sync_repository.dart:45,64,70` — every reader
  filters `synced = false`; nothing reads a synced row.
- `doc/adr/0021-foreground-sync-and-best-effort-delivery.md:39` and
  `doc/architecture.md:325` — both already call the queue an outbox.
- `doc/adr/0016-snapshot-cadence-and-retention.md` — history is a
  server-side concern, with retention policy deliberately deferred.
- `backend/src/main/kotlin/com/keepclone/backend/sync/SyncService.kt:137`
  vs `:180-187` — `purgeRecord` writes a tombstone, `purgeSnapshots` does
  not, so version-level deletes never reach siblings.
- `git log -S "durable log"` — reaches only `a744a1b chore: initial
  import`; no rationale was lost.
- architecture-and-drift-review.md A2
