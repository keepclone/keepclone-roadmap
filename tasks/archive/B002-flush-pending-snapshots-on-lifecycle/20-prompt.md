# Execution Prompt

Migrated from the legacy roadmap. Read `10-description.md` first: this
prompt assumes its context and evidence and does not repeat them.

---

Two parts. First, register a WidgetsBindingObserver in _SignedInApp
(frontend/lib/app.dart) that calls SnapshotQueue.flushAll() on
AppLifecycleState.paused and detached, removed again in dispose. Second, add
a startup reconciliation that queues any note whose updatedAt is newer than
its newest queue row, so a version lost to a process kill is recovered
rather than waiting for the next edit. Test both. Record the process-death
case in ADR-0016 beside the 5s debounce and the commit on close. Run `fvm
flutter analyze` and `fvm flutter test`.
