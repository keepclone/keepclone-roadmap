# Execution Log

## 2026-08-03 — agent — context read, execution started

Read `00-meta.yml`, `10-description.md`, `20-prompt.md`, `30-plan.md`,
`doc/adr/0022-features-are-modules.md`, and the code the plan names:
`app.dart`, `sync_engine.dart`, `sync_api_client.dart`,
`http_sync_transport.dart`, `sync_codec.dart`, `api_client.dart`,
`auth_service.dart`, `account_screen.dart`, `notes_list_cubit.dart`,
`main.dart`, `test/support/test_harness.dart`, `test/app_test.dart`.

No dependencies (`depends_on: []`). Status moved `ready → in-progress`.

Findings that shape the work, beyond what the plan already recorded:

- **`NotesListCubit.syncNow()` has no caller today.** It is still rewired
  onto `SyncModule` as the plan says — leaving it on `SyncEngine` would
  keep the provider entry alive for dead code — but nothing observable
  changes for it.
- **`fake_async` is a *transitive* dependency** (via `flutter_test`), so
  importing it directly is a `depend_on_referenced_packages` violation.
  It has to be promoted to a dev dependency. Nothing new enters the
  dependency tree; only the import becomes legal.
- **`Logger('x').onRecord` never fires** while `hierarchicalLoggingEnabled`
  is false — `package:logging` publishes to the root logger only. The
  logging assertions therefore listen on `Logger.root.onRecord` and filter
  by `loggerName`.

Next: write `core/module.dart`, the two sync value types, and the
scheduler.

## 2026-08-03 — agent — implementation

Written in plan order, and the plan held. Two places where the code had to
settle something the plan left open, recorded here rather than silently:

- **The activation stream is single-subscription, not broadcast.** The
  plan's Risks name "a broadcast stream with no listener drops events" and
  ask for a careful construction order. A plain `StreamController` removes
  the hazard rather than documenting it: the scheduler is its only
  subscriber, and anything emitted before that subscription exists is
  buffered rather than lost. `outcomes` stays broadcast, because it
  genuinely has two listeners (the module now, `F001` later).
- **`SyncModule.teardown`.** `Module.dispose()` is `void` by ADR-0022, so
  nothing can await the release of the last stack — and a test has to.
  `dispose()` starts the teardown and stores its future; `teardown` (marked
  `@visibleForTesting`) exposes it. The widget tree still never blocks.

The keyring guard is where `F031` expects it: inside `SyncModule._assemble`,
expressed as which `SyncActivation` gets emitted. Nothing outside
`SyncModule` and `SyncScheduler` mentions the keyring, so `F031`'s
precondition holds.

Next: tests.

## 2026-08-03 — agent — two defects the tests found

Both were real, and neither was visible by reading the code.

**1. `await subscription.cancel()` never resumes under a fake clock.**
`SyncScheduler.dispose()` hung: with nothing to unwind, `cancel()` returns
Dart's shared pre-completed future, which belongs to the *root* zone, so
the continuation is scheduled on the real microtask queue — which
`fake_async` never turns. This was not only a test problem: every widget
test runs under the same fake clock, so `tearDownHarness` would have hung
too. The cancel takes effect synchronously, so both `SyncScheduler` and
`SyncModule` now start it without awaiting, with the reason at the call
site. Also added to `frontend/doc/architecture.md`'s "things that bit us",
because nothing about the call site suggests it.

**2. Teardown could strand an open `ApiClient`.** `SyncModule._tearDown`
originally disposed the scheduler first and closed the activation stream
after. If an activation was still buffered at that moment, the scheduler
cancelled its subscription before receiving it, and the stack inside that
activation — which only the scheduler ever releases — was left with its
client open and no reference to it anywhere. The order is now: close and
*await* the activation stream, which completes only once every activation
has been delivered, then dispose the scheduler.

One thing the tests exposed that is **not** being fixed: `syncNow()`
answers for the activation the scheduler has *received*, so a request made
in the same turn of the event loop as a sign-in reports
`SyncSkipped(suspended)`. That falls out of the settled decision that the
link between the two is a stream. Every real caller is a button press,
frames later, and the periodic loop covers the gap regardless — so it is
documented on `SyncModule.syncNow` and the module tests settle the queue
explicitly rather than being written around it.

Next: docs, then analyze/test/format.

## 2026-08-03 — agent — validation

`fvm flutter analyze`: clean, 0 issues. `fvm flutter test`: 253 tests, all
passing — including `test/integration/live_backend_sync_test.dart`, which
found a backend running and did not skip itself.

`fvm dart format .` reformatted five files this task never touched
(`test/auth/device_name_repository_test.dart`,
`test/notes/editor_session_test.dart`,
`test/settings/recovery_kit_flag_test.dart`,
`test/sync/record_id_shape_test.dart`, `test/sync/sync_codec_test.dart`)
— pre-existing drift, reverted to keep the diff to this task.

Beyond the plan's file list: `fake_async` promoted from transitive to a dev
dependency (nothing new in the tree, only the import made legal), and
`tearDownHarness` in `test/support/test_harness.dart` now disposes the
module before closing the database, for the same ordering reason its
existing comment records.

Status moved `in-progress → review`.
