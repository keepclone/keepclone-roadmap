# Analysis

Position 9 of 34 in the v1 execution order.

The second data-loss path: an edit killed inside the debounce window never
gets a queue row. Independent of everything else in v1, so it can land any
time after the instrumentation.

The plan carried over from the legacy roadmap proposed comparing each note's
`updatedAt` to its newest queue row at startup. That does not work:
`record_snapshots` is an outbox and `forgetDelivered` deletes a row on ack
(`U002`), so a settled online device has no queue rows and every note would
qualify. Since ADR-0016 retains every version of a note, that would deposit
a duplicate version per note per launch — a worse bug than the one being
fixed.

# Implementation Strategy

Two halves of one rule: no edit stays only in memory.

**Leaving the foreground.** `core/lifecycle/on_leaving_foreground.dart` is a
small widget that turns the app leaving the screen into a callback;
`app.dart` wires it to `SnapshotQueue.flushAll`. The observer boilerplate
lives in `core/` rather than in `app.dart` because ADR-0022 is binding on
new work and its "Why" is specifically about this kind of logic accreting on
a widget state there. It sits inside `App` rather than around it in
`main.dart` because `F039` adds the exit push to the same callback and needs
`_syncModule`.

It listens on `AppLifecycleState.hidden`, not `paused`: per the Flutter 3.32
SDK, `paused` is only ever entered on iOS and Android and `detached` only
there and on the web, while `hidden` is reached on every platform and is
synthesized on the way to the others exactly so one handler can serve all.
A desktop window close reaches none of them, so `didRequestAppExit` covers
it — and it is the one exit that can be awaited rather than started.

**A process that ends.** Persist the *schedule*, not a watermark. A new
`scheduled_snapshots` table (record id, kind — no content) gets a row when a
record is first scheduled, deleted in the same transaction that writes its
queue row. `SnapshotQueue.resumeScheduled()` re-arms and immediately flushes
whatever is left there.

That row is written in the transaction that materialized the change, not
after it: `scheduleX` returns a future and each repository awaits it inside
its own `_db.transaction`. Drift resolves statements through `Zone.current`,
so joining costs a wrapper in the repositories and nothing handed to the
queue.

It runs from a post-frame callback in `App.initState`, **not** before
`runApp`. Nothing on screen reads a queue row, so a launch must not spend
time on it, and drift serialises on one connection — running it first would
have put the UI's own queries behind it. Being fire-and-forget, it catches
and logs at severe rather than throwing into nothing, which is the failure
policy the sync loop already follows.

The per-kind dispatch this needs (a stored kind has to find its assembler)
is folded into the four `scheduleX` methods' existing one, as a single
exhaustive `_assemble`. Inverting it so each feature assembles its own
records is `T015` and its open question 2, not this task.

Why this shape rather than a per-record "last captured" timestamp:

- It names the lost records instead of inferring them, so a pulled note is
  never mistaken for a local edit and pushed back at the sibling that sent
  it — the thing `SyncRepository` is explicitly built not to do.
- It covers every kind: the kind is known at schedule time, and labels,
  settings and device names have no single timestamp to compare.
- Nothing new depends on two clocks agreeing.

`schemaVersion` stays 1 and the table is folded into the initial schema,
which is what `U002` settled three days earlier: there is no install worth
migrating, and a local dev database is deleted rather than upgraded.

# Files to Modify

- `frontend/lib/sync/data/scheduled_snapshots_table.dart` — new.
- `frontend/lib/core/lifecycle/on_leaving_foreground.dart` — new.
- `frontend/lib/sync/data/snapshot_queue.dart` — write the schedule down,
  delete it with the queue row, `resumeScheduled()`; `_Pending` becomes
  `_Scheduled` so the table and the buffer share one name.
- `frontend/lib/database/app_database.dart` — register the table.
- `frontend/lib/sync/data/sync_repository.dart` — `_forget` drops the
  schedule with everything else it drops.
- `frontend/lib/notes/data/note_repository.dart`,
  `frontend/lib/notes/data/document_repository.dart`,
  `frontend/lib/notes/data/label_repository.dart`,
  `frontend/lib/auth/data/device_name_repository.dart`,
  `frontend/lib/settings/data/settings_repository.dart` — write and schedule
  in one transaction.
- `frontend/lib/app.dart` — wire `OnLeavingForeground`; take the queue; call
  `resumeScheduled()` after the first frame.
- `frontend/lib/main.dart` — pass the queue to `App`.
- `frontend/test/sync/snapshot_queue_test.dart`,
  `frontend/test/core/on_leaving_foreground_test.dart`,
  `frontend/test/app_test.dart` — tests.
- `doc/adr/0016-snapshot-cadence-and-retention.md`,
  `doc/architecture.md`, `frontend/doc/architecture.md` — docs.

# Task Checklist

- [x] `OnLeavingForeground` flushes the queue on `hidden` and on an exit
      request, and unregisters on dispose.
- [x] `scheduled_snapshots` mirrors the queue's buffer durably.
- [x] A schedule commits with the change it describes, in one transaction.
- [x] `resumeScheduled()` takes the snapshots a process that ended did not,
      and nothing else, off the startup path.
- [x] Tests: the queue across a simulated restart, the lifecycle widget on
      every path, and the app-level wiring for both halves.
- [x] ADR-0016 records the process-death case; both architecture docs updated.
- [x] `fvm flutter analyze` and `fvm flutter test`.

# Risks

- **A stale local dev database.** Adding a table while `schemaVersion` stays
  1 means Drift will not rebuild an existing file. Since the recovery no
  longer runs before `runApp`, the symptom is a severe log and schedules
  that fail rather than a crash at launch; the mitigation is deleting the
  local database, called out in `50-result.md`.
- **A schedule that outlives its own write.** `scheduleX` returns a future
  and every repository awaits it inside the transaction that materialized
  the change, so the two commit together. The cost to watch: a `Timer`
  created inside that transaction inherits its zone and fires its flush into
  a transaction that committed long before, so the queue creates timers in
  the zone it was built in.
- **The callback can fire more than once for one exit.** Everything hanging
  off it must be safe to call again; `flushAll` is.
- **Platform coverage is uneven and deliberately not load-bearing.** A
  killed process reports nothing anywhere, and a closing browser tab may
  report nothing at all. The flush is the optimization; the stored schedule
  is the guarantee.
