# Analysis

Position 9 of 36 in the v1 execution order.

Settles what a queue row is before v2 and v3 push far more versions through
it. Unbounded local growth is cheap to fix now and expensive to discover
later. `B002` is ordered directly after this because its startup
reconciliation is defined in terms of a note's newest queue row, so it needs
the answer rather than the question.

The decision itself is made and recorded in `10-description.md`; this plan
covers only how to land it. Two independent changes travel together because
they are the same confusion seen from two sides: one table claims a
responsibility it does not have, and the table beside it is named for its
shape rather than its job.

No ADR changes. ADR-0021 already calls the queue an outbox, so this brings
the frontend component doc into line with a decision that is already
recorded rather than making a new one.

# Implementation Strategy

Do the behavioural change first and get the suite green, then the rename.
Keeping them in separate passes means a delivery bug cannot hide inside a
mechanical diff.

## Pass 1 — the outbox

Delete on ack rather than flagging. The `synced` column goes with it: once
rows die on ack, every surviving row is unsent by construction, so the
column can only ever hold `false`.

The three accessors that encode the flag get named for the new contract:

| Now | Becomes | Why |
| --- | --- | --- |
| `unsyncedSnapshots()` | `queuedSnapshots()` | every row is queued now |
| `markSynced(localIds)` | `forgetDelivered(localIds)` | it deletes; the old name would be a lie |
| `pendingChangeCount()` | unchanged | still what the UI asks for, now a plain `count(*)` |

`_forget` keeps deleting a purged note's queue rows and drops its
`synced = false` filter. The reason it exists — a pending push would
resurrect a note the account deleted — moves from an inline remark to the
method's doc, since it is now the only conditional deletion left.

Delivery safety is unchanged and worth stating in the doc comment: the
delete runs after the ack, a lost ack leaves the row queued, and the server
dedupes the replay on `client_change_id`.

## Pass 2 — the renames

Mechanical and compiler-guided. Rename the file, the table class, the
generated row class and the three accessors, then regenerate. Give both
tables doc comments that distinguish them explicitly — one holds what this
device owes the server, the other what it owes the server a delete of —
so the similar names stop reading as one scheme.

`SnapshotRecord` → `QueuedSnapshot` travels with them. It is the same
vocabulary problem: "record" already names what `recordId` identifies, and
`SnapshotRecord` is `RecordSnapshots` reversed into a different meaning.
The rename leaves `sync_transport.dart` naming its two types for the two
directions they travel — `QueuedSnapshot` outbound with a `localId`,
`RemoteSnapshot` inbound with a `seq`.

## Pass 3 — the docs

`frontend/doc/architecture.md` loses the durable-log sentence and gains the
outbox rule with its reason. Leave the *labels* table's "rows are never
deleted" note alone: that invariant is real and unrelated.

# Files to Modify

## Source

- `frontend/lib/sync/data/record_snapshots_table.dart` — drop `synced`,
  replace the durable-log comment with the outbox rule.
- `frontend/lib/sync/data/record_versions_table.dart` → rename to
  `pending_snapshot_purges_table.dart`; `RecordVersions` →
  `PendingSnapshotPurges`, `@DataClassName('RecordVersionRow')` →
  `PendingSnapshotPurgeRow`.
- `frontend/lib/database/app_database.dart` — import and `tables:` list.
  `schemaVersion` stays 1.
- `frontend/lib/sync/data/sync_repository.dart` — `:45` `:64` `:70` `:285`
  for the outbox; `:224` `:234` `:251` for the ledger rename; `:131` is the
  pull-side call site of `trackServerVersion`.
- `frontend/lib/sync/domain/sync_engine.dart` — `:135` `:139` `:148`
  `:182` `:185`.
- `frontend/lib/sync/domain/sync_transport.dart` — `:12` `SnapshotRecord` →
  `QueuedSnapshot`, `:87` the `push` signature, and `:5`, whose `localId`
  doc says "used only to mark the row synced afterwards"; it now deletes.
- `frontend/lib/sync/domain/http_sync_transport.dart:26` and
  `frontend/lib/sync/domain/mock_sync_transport.dart:20` — the two `push`
  implementations.

## Generated

- `frontend/lib/_gen/database/app_database.g.dart` — via
  `fvm dart run build_runner build --delete-conflicting-outputs`.

## Tests

Asserting on `synced`, so they need rewriting rather than renaming:

- `frontend/test/database/app_database_test.dart:55-69` — "a queued
  snapshot starts unsynced" becomes a statement about the row existing.
- `frontend/test/sync/sync_engine_test.dart:226-236` — "marks them synced"
  becomes "removes them"; "already-synced snapshots are not pushed again"
  becomes the replay case, since there is no synced row left to skip.
- `frontend/test/notes/note_repository_test.dart:117-118`,
  `frontend/test/notes/label_repository_test.dart:217-243` — these simulate
  "already pushed" by writing `synced = true`; they now delete the row.

Naming the renamed type, so compile-only:

- `frontend/test/sync/http_sync_transport_test.dart:61`
- `frontend/test/sync/sync_engine_test.dart:27,64`

Needing no change at all, confirmed during execution:
`snapshot_queue_test.dart`, `recovery_kit_flag_test.dart`,
`device_name_repository_test.dart`, `document_repository_test.dart` and
`editor_session_test.dart` all write through
`RecordSnapshotsCompanion.insert`, which never named `synced` and never named
the renamed type.

New coverage:

- A row is present before the push and absent after the ack.
- A push whose ack was lost is replayed without duplicating work — the row
  survives the failed attempt and the server's idempotency handles the rest.
- A version a sibling pushed is purged once this device replaces it. Added
  in review: the existing purge test is single-device, so both seqs came
  from push acks and the pull-side ledger write had no coverage at all.

## Docs

- `frontend/doc/architecture.md:201-202` — the durable-log claim.
- `frontend/doc/architecture.md:137` and `:151` — found during execution;
  both name `record_versions`, which the rename makes stale.

Deliberately left alone: `frontend/tool/golden_path_check.py:435-446` queries
`note_changes` and `document_changes` for `synced = 0`. Those tables do not
exist; the script is already broken against the current schema, which is
`D007`'s job.

# Task Checklist

- [x] Delete queue rows on ack; drop the `synced` column and every filter.
- [x] Rename `unsyncedSnapshots` → `queuedSnapshots` and `markSynced` →
      `forgetDelivered`.
- [x] Keep `_forget`'s queue deletion and move its reason into the doc.
- [x] Rename `RecordVersions` → `PendingSnapshotPurges` and its file and
      row class to match.
- [x] Rename `rememberVersion` → `trackServerVersion`,
      `supersededVersions` → `purgeableSeqs`, `forgetVersions` →
      `forgetPurgedSeqs`. Leave `keepsOnlyNewestVersion` alone.
- [x] Cover the pull-side ledger write with a two-device test.
- [x] Rename `SnapshotRecord` → `QueuedSnapshot` across the transport, both
      implementations, the repository and the tests.
- [x] Give both tables doc comments that distinguish their responsibilities.
- [x] Fix `sync_transport.dart:5`'s `localId` doc.
- [x] Regenerate with `build_runner`.
- [x] Rewrite the tests asserting on `synced`; add the ack-boundary and
      lost-ack cases.
- [x] Replace the durable-log language in `frontend/doc/architecture.md`
      with the outbox rule and its reason.
- [x] `fvm flutter analyze` clean, `fvm flutter test` passing.

# Risks

- **~~`trackPushedSnapshot` has two callers, and one did not push.~~**
  Settled in review: renamed to `trackServerVersion`, and the pull-side
  caller — which turned out to be load-bearing rather than incidental, and
  wholly untested — gained a two-device test. `10-description.md` records
  the reasoning.
- **A local dev database will not survive the shape change.** Dropping a
  column and renaming a table while `schemaVersion` stays 1 means Drift will
  not rebuild an existing file, so a dev install fails at runtime. This is
  the documented trade-off in `app_database.dart` ("no install worth
  migrating"); the mitigation is deleting the local database, and it should
  be called out in `50-result.md` so manual testing is not a surprise.
- **Dropping `synced` removes the only in-flight marker.** Nothing needs one
  today because the scheduler serialises flushes, but `F040`'s background
  job introduces a second drainer. If it needs to distinguish "being pushed"
  from "queued", that is `F040`'s column to add, with a reader — not a
  reason to keep this one.
- **`clearAccountData` iterates `allTables`.** The renamed table stays
  covered automatically, but confirm it after regeneration rather than
  assuming; sign-out leaving a purge ledger behind would be silent.
