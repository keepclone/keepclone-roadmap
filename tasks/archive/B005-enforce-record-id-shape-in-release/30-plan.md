# Analysis

Position 10 of 34 in the v1 execution order.

Guards the shape of every record id written from here on, so it belongs
before the editor, trash and import work write more of them.

# Implementation Strategy

The rule already exists as a predicate, `isRecordIdShape` in
`sync/domain/record_ids.dart`. Add the guard beside it rather than inlining
an `if` at the call site: one concept keeps one name, and the reasoning for
throwing rather than asserting belongs with the rule, not with the queue that
happens to be its only caller today.

`SnapshotQueue._schedule` then reads as one line, and the queue keeps no
opinion about what a record id looks like.

# Files to Modify

- `frontend/lib/sync/domain/record_ids.dart` — the guard.
- `frontend/lib/sync/data/snapshot_queue.dart` — assert replaced by the call.
- `frontend/test/sync/record_id_shape_test.dart` — the new tests.
- `frontend/test/sync/snapshot_queue_test.dart` — header comment, which says
  the queue asserts.
- `doc/security.md`, `doc/adr/0018-records-on-the-wire.md`,
  `doc/architecture.md` — all three say the client asserts it.

# Task Checklist

- [x] Promote the record-id shape assert in
      frontend/lib/sync/data/snapshot_queue.dart to a check that throws in
      every build mode - one regex per queued record against a 5s debounce
      is not a cost worth an assert.
- [x] Choose the exception type deliberately and make the failure loud, not
      silent.
- [x] Extend test/sync/record_id_shape_test.dart to prove the check holds
      outside debug semantics, then confirm doc/security.md and ADR-0018 are
      accurate as written.
- [x] Run `fvm flutter analyze` and `fvm flutter test`.

# Risks

- **A test spelling an id `note-1` would start failing.** Checked before
  implementing: the existing tests already use real v4 UUIDs.
- **`resumeScheduled` swallows the throw into a `severe` log.** Only reachable
  from a `scheduled_snapshots` row written by a build predating this check.
  Left as is and recorded in `40-log.md`; per-row error isolation there is a
  separate decision.
