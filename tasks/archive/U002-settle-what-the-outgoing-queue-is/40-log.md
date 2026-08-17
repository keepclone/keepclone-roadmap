# Execution Log

## 2026-08-04 — agent — started execution

`ready` → `in-progress`. Re-read `10-description.md`, `20-prompt.md` and
`30-plan.md`, then swept the frontend for every identifier the task touches
(`synced`, `SnapshotRecord`, `recordVersions`, and the four accessors).

Two corrections to the plan's file list, made before touching code:

- **Five of the "compile-only" test files need no change at all.**
  `snapshot_queue_test.dart`, `recovery_kit_flag_test.dart`,
  `device_name_repository_test.dart`, `document_repository_test.dart` and
  `editor_session_test.dart` insert into `record_snapshots` through
  `RecordSnapshotsCompanion.insert`, which never named `synced` (it has a
  default) and never named `SnapshotRecord`. Dropping the column and
  renaming the type leaves them untouched. Listing them was over-cautious,
  not wrong.
- **`frontend/doc/architecture.md` needs three edits, not one.** The plan
  named only `:201-202`. The table of tables at `:136-137` and the
  paragraph at `:151` also name `record_versions`, which the rename makes
  stale.

Also noted, and deliberately left alone: `tool/golden_path_check.py:435-446`
queries `note_changes` and `document_changes` for `synced = 0`. Those tables
do not exist and have not for some time — the script is already broken
against the current schema, which is what `D007` exists to repair. Touching
it here would be scope this task did not ask for.

Next: pass 1, the outbox.

## 2026-08-04 — agent — pass 1, the outbox

`record_snapshots` lost its `synced` column. `markSynced` became
`forgetDelivered` and now deletes; `unsyncedSnapshots` became
`queuedSnapshots` and no longer filters; `pendingChangeCount` is a plain
`count(*)`. `_forget` dropped its `synced = false` filter and its inline
remark moved into the method doc, since it is now the only conditional
deletion of a queue row left in the file.

Delivery safety is stated in the table's doc comment rather than left
implicit: the delete runs after the ack, a lost ack leaves the row queued,
and the server dedupes the resend on `client_change_id`.

## 2026-08-04 — agent — pass 2, the renames

`RecordVersions` → `PendingSnapshotPurges`, file renamed with `git mv` so
history follows. `rememberVersion` → `trackPushedSnapshot`,
`supersededVersions` → `purgeableSeqs`, `forgetVersions` →
`forgetPurgedSeqs`. `SnapshotRecord` → `QueuedSnapshot` across the
transport, both implementations, the repository and the tests.

**Decision on the flagged risk.** The plan flagged that
`trackPushedSnapshot` has two callers and one of them pulls rather than
pushes (`sync_repository.dart:131`). Implemented under the name the task
asks for rather than substituting `trackServerVersion`: the name is in the
Acceptance Criteria and was chosen by the user, so changing it here would
be reopening a settled decision inside an execution pass. Mitigated by
naming both callers in the method's doc comment, so the name cannot mislead
a reader who opens it. Raised in `50-result.md` as a follow-up instead.

## 2026-08-04 — agent — pass 3, docs and tests

Both tables now carry doc comments that state which responsibility each
holds. `frontend/doc/architecture.md` lost the durable-log claim and gained
the outbox rule with its reason, and the two `record_versions` references
found above were updated with it.

Tests: the four that asserted on or wrote `synced` were rewritten rather
than renamed. `_FakeServer` in `sync_engine_test.dart` gained real
idempotency — it now keys stored snapshots on `clientChangeId` and returns
a null `firstSeq`/`lastSeq` when every snapshot in a push was a replay,
which is the contract `PushAck` documents and the fake previously stubbed
past. That is what makes the new lost-ack test mean anything.

Two new tests, as the acceptance criteria ask: a row crossing the ack
boundary, and a push whose ack was lost being replayed without the server
storing it twice.

Next: regenerate, analyze, test.

## 2026-08-04 — agent — validation

`fvm dart run build_runner build`, then `fvm flutter analyze` (no issues)
and `fvm flutter test` (254 passing, 0 failing). Confirmed in the generated
schema that `synced` is gone, the table is `pending_snapshot_purges`, and
`allSchemaEntities` still lists it — so `clearAccountData`, which iterates
`allTables`, keeps covering it. That was the fourth risk in the plan.

**Mutation check on the new lost-ack test.** A test that only ever sees the
happy path is worth little, so the ordering it exists to protect was broken
on purpose: `forgetDelivered` moved above `push` in `_pushQueued`. Exactly
one test failed — the new one — and every other test in the file still
passed, which is what a specific, load-bearing assertion looks like. Change
reverted.

`fvm dart format` reformatted five test files this task never touched
(`device_name_repository_test.dart`, `editor_session_test.dart`,
`recovery_kit_flag_test.dart`, `record_id_shape_test.dart`,
`sync_codec_test.dart`). That is unrelated churn in a diff a reviewer has
to read, so it was reverted; the five were already unformatted before this
task and remain a separate matter.

`in-progress` → `review`.

## 2026-08-05 — agent — review feedback: the ledger write is named for the server

Reviewer settled the name flagged in pass 2, in the other direction: the
pull-side caller is not a leftover to delete but the reason the purge works
across devices. `trackPushedSnapshot` → `trackServerVersion`, and
`10-description.md` now records why, so the rejected name keeps its
reasoning rather than vanishing from the task.

The trace that settles it: A pushes labels at seq 50 and has nothing
purgeable, since 50 is its newest. B pulls and tracks 50, edits, pushes at
seq 60, and can now purge 50. Without the pull-side write B's ledger holds
only `{60}` — its own newest — so seq 50 survives on the server until A
happens to push again. Purging needs the *predecessor's* seq, and a pull is
the only channel by which a device learns a seq it did not write.

**That path had no coverage.** Confirmed by deleting the call before
writing anything: all 254 tests still passed. `pushing a labels record
purges the version it replaced` is single-device, so both seqs come from
push acks. New test: `a version a sibling pushed is purged once ours
replaces it` — the sibling writes the labels record, this device pulls and
adopts it, then creates a label and flushes; the sibling's seq is purged.

Its first run failed on `isRecordIdShape`, which asserts record ids are v4
UUIDs — `'labels-record'` is not one. Fixed by using real UUIDs, with the
reason in the test, since the assertion is a security property
(`doc/security.md`) and not an inconvenience to route around.

Mutation-checked the same way as the lost-ack test: with the pull-side
`trackServerVersion` call removed, exactly one test failed — the new one —
and the other 18 in the file passed. Restored.

`fvm flutter analyze` clean, `fvm flutter test` 255 passing, 0 failing.
`dart format` run on the three touched files only.
