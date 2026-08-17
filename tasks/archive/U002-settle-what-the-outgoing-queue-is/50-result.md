# Commit

```
refactor(sync): make the outgoing queue an outbox and name the purge ledger

record_snapshots claimed to be a durable log while every reader filtered
synced = false and nothing read a delivered row. Rows now die on the ack,
which makes the claim true instead of aspirational and stops the table
growing without bound. The synced column goes with it: once rows die on the
ack, every surviving row is unsent by construction.

Deleting after the ack rather than before is what keeps it safe -- a lost
ack leaves the row queued, and the server dedupes the resend on
client_change_id.

record_versions is renamed to pending_snapshot_purges, so the table beside
the outbox is named for its job rather than its shape, and SnapshotRecord
to QueuedSnapshot, so the transport's two types are named for the two
directions they travel.
```

# Summary

Two changes, one confusion. `record_snapshots` was carrying three
responsibilities — an outbox, an aspirational local history, and a content
store — and only the first had a caller; `record_versions` beside it read as
its sibling while holding something else entirely.

The queue is now an outbox. `synced` is gone, delivered rows are deleted, and
the durable-log language is gone from both the table's doc comment and
`frontend/doc/architecture.md`, replaced by the outbox rule with the reason
beside it. The purge ledger is now `PendingSnapshotPurges`, and both tables
carry doc comments that say what separates them: one is what this device owes
the server, the other is what it owes the server a *delete* of.

No ADR changed. ADR-0021 and `doc/architecture.md` already called the queue
an outbox; this makes the frontend component doc agree with a decision that
was already recorded.

# Changes

## The outbox

- `record_snapshots_table.dart` — `synced` dropped. The durable-log comment
  is replaced by the outbox rule, the delivery-safety argument, and a
  sentence distinguishing the table from the ledger beside it.
- `sync_repository.dart` — `unsyncedSnapshots()` → `queuedSnapshots()` with
  no filter; `markSynced()` → `forgetDelivered()`, which deletes;
  `pendingChangeCount()` is a plain `count(*)`.
- `_forget` dropped its `synced = false` filter, and its inline remark moved
  into the method doc — it is now the only place a queue row dies without
  having been delivered, which is worth stating where a reader will look.
- `sync_engine.dart` — call sites, with the ack-then-delete order unchanged.

## The names

| Was | Is |
| --- | --- |
| `RecordVersions` / `RecordVersionRow` | `PendingSnapshotPurges` / `PendingSnapshotPurgeRow` |
| `record_versions_table.dart` | `pending_snapshot_purges_table.dart` (`git mv`, so history follows) |
| `rememberVersion` | `trackServerVersion` |
| `supersededVersions` | `purgeableSeqs` |
| `forgetVersions` | `forgetPurgedSeqs` |
| `SnapshotRecord` | `QueuedSnapshot` |

`RecordKind.keepsOnlyNewestVersion` kept its name, as the task asks: there
"version" means how many the server retains, which is the right word.

The ledger write is `trackServerVersion`, not the `trackPushedSnapshot` the
task first named. It has two callers and only one of them pushed — the pull
path records a version a sibling wrote — and that caller is what makes the
purge work across devices at all. `10-description.md` carries the reasoning
and the rejected name.

`schemaVersion` stays 1. `app_database.dart` documents that there is no
install worth migrating, so the shape change is folded in rather than given a
migration step. The generated schema is not in the diff — `frontend/.gitignore`
excludes `_gen/`, so it is a local build artifact, and a reviewer needs
`build_runner` to have run.

# Tests

`fvm flutter analyze` — no issues. `fvm flutter test` — **255 passing, 0
failing**.

Rewritten rather than renamed, because they asserted on or wrote `synced`:

- `app_database_test.dart` — "a queued snapshot starts unsynced" is now
  about the row being in the outbox at all.
- `sync_engine_test.dart` — "marks them synced" became "leaves the outbox
  once the push is acked"; "already-synced snapshots are not pushed again"
  became "a delivered snapshot is not pushed again".
- `note_repository_test.dart`, `label_repository_test.dart` — three places
  simulated "already pushed" by writing `synced = true`; they now delete the
  row, which is what delivery does.

New:

- **A row crosses the ack boundary** — queued before the flush, absent from
  `record_snapshots` after it.
- **A push whose ack was lost is replayed, not duplicated** — the row
  survives the failed attempt, the resend is deduplicated server-side, and
  the account ends with one stored version.
- **A version a sibling pushed is purged once ours replaces it** — the
  two-device case, which had no coverage: `pushing a labels record purges
  the version it replaced` is single-device, so both seqs came from push
  acks and the pull-side ledger write was never exercised. Confirmed by
  deleting that write before the test existed and watching all 254 tests
  still pass.

To make the second mean anything, `_FakeServer` gained the idempotency it
previously stubbed past: it keys stored snapshots on `clientChangeId` and
returns a null `firstSeq`/`lastSeq` when every snapshot in a push was a
replay, which is the contract `PushAck` documents.

Both new tests were checked against a mutation rather than trusted. Moving
`forgetDelivered` above `push` in `_pushQueued` failed exactly one test —
the lost-ack one. Removing the pull-side `trackServerVersion` call failed
exactly one test — the two-device one. Both times the rest of the file
stayed green.

Five test files the plan listed as needing a compile-only touch needed no
change at all; they write through `RecordSnapshotsCompanion.insert`, which
never named `synced`.

# Documentation

- `frontend/doc/architecture.md` — the durable-log claim is replaced by the
  outbox rule and *why* it is one: nothing reads a delivered row, and a local
  mirror could not converge anyway, since a version-level purge writes no
  tombstone and pull is a forward-only scan. Links ADR-0021 and ADR-0016.
- The same file's table of tables and its purge-ledger paragraph now name
  `pending_snapshot_purges`, and the paragraph states what separates the two
  tables.
- Both table doc comments carry that distinction too, so the code says it
  where a reader meets it.

# Follow-up

- **A local dev database will not survive this.** Dropping a column and
  renaming a table with `schemaVersion` still 1 means Drift will not rebuild
  an existing file — a dev install fails at runtime until the local database
  is deleted. This is the documented trade-off in `app_database.dart`; the
  test suite is unaffected because it builds in memory per test.
- **`tool/golden_path_check.py:435-446`** still queries `note_changes` and
  `document_changes` for `synced = 0`. Those tables do not exist and have
  not for some time, so the script was already broken against the current
  schema — left for `D007`, which exists to repair it, rather than pulled
  into this diff.
- **`F040`** introduces a second drainer and may want an in-flight marker.
  That is its column to add, with a reader — not a reason to have kept this
  one.
- Five test files remain unformatted (`device_name_repository_test.dart`,
  `editor_session_test.dart`, `recovery_kit_flag_test.dart`,
  `record_id_shape_test.dart`, `sync_codec_test.dart`). `dart format` was run
  and then reverted on them, to keep unrelated churn out of this diff.
