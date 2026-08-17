# Execution Prompt

Migrated from the legacy roadmap. Read `10-description.md` first: this
prompt assumes its context and evidence and does not repeat them.

---

Promote the record-id shape assert in
frontend/lib/sync/data/snapshot_queue.dart to a check that throws in every
build mode - one regex per queued record against a 5s debounce is not a cost
worth an assert. Choose the exception type deliberately and make the failure
loud, not silent. Extend test/sync/record_id_shape_test.dart to prove the
check holds outside debug semantics, then confirm doc/security.md and
ADR-0018 are accurate as written. Run `fvm flutter analyze` and `fvm flutter
test`.
