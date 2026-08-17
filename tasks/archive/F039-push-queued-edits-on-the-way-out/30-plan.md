# Plan — F039

# Analysis

Both halves this task needs already exist and were built expecting it.

- `OnLeavingForeground` (`core/lifecycle/`) fires `onLeaving` on
  `AppLifecycleState.hidden` — the one state every platform reaches —
  unawaited, and again from `didRequestAppExit`, awaited. Its doc comment
  already states the contract a caller must satisfy: safe to run more than
  once, and never delaying the platform.
- `app.dart:104` passes `snapshotQueue.flushAll` to it, with a comment
  reserving that callback for this task and explaining why the observer sits
  inside `App` at all.
- `SyncScheduler.syncNow()` joins a flush in flight rather than starting a
  second, and answers `SyncSkipped` instead of throwing when a precondition
  fails. `SyncModule.syncNow()` is its public face.
- `frontend/doc/architecture.md:400` already predicts the shape: "the exit
  push (`F039`) … belongs on `SyncModule`: another caller of `syncNow()`".

So the work is one method and one wire, plus tests and the doc corrections.

**What the exit attempt actually runs.** `syncNow()` runs
`SyncEngine.flush()` whole: bootstrap, `_pullAll`, `_pushQueued`,
`_purgeSuperseded`, `_purgeExpiredTrash`. The pull goes first and costs a
round-trip before the push this task exists for. That is accepted — on a
device that has been open it is one empty page, and a push-only path would
be a second way past the in-flight guard and would invert the engine's
documented pull-then-push ordering.

**Why the desktop path is awaited.** `didRequestAppExit` is the only exit
the platform *asks* about. `ApiClient` sets no request timeout anywhere
(`core/network/api_client.dart`), so an unbounded await there would let an
unreachable-but-hanging server hold the window open. A fixed 2-second bound
makes it the best window the app has without making it a hazard.

**Ordering is load-bearing.** `flushAll` turns the debounce buffer into
queue rows; `_pushQueued` reads rows. A push before the flush carries the
previous version and the just-written edit waits for the next launch —
exactly the bug this task is about.

**No interaction with ADR-0024.** Which queued rows are pushable is
`SyncEngine`'s question and is unchanged here.

# Implementation Strategy

`SyncModule` gains the behaviour; `app.dart` only rewires.

```dart
// sync/sync_module.dart
SyncModule({
  ...,
  required SnapshotQueue snapshotQueue,
  Duration exitPushTimeout = const Duration(seconds: 2),
});

/// Makes what is buffered durable, then tries to deliver it, as the app
/// leaves the foreground (`ADR-0021`).
Future<void> deliverOnTheWayOut() async {
  await _snapshotQueue.flushAll();
  await _scheduler.syncNow().timeout(
    _exitPushTimeout,
    onTimeout: () => const SyncSkipped(SyncSkipReason.timedOut),
  );
}
```

Then `app.dart`:

```dart
OnLeavingForeground(
  onLeaving: _syncModule.deliverOnTheWayOut,
  child: ...
)
```

The single callback serves both exits without knowing which one it is on:
`OnLeavingForeground` decides who waits. On `hidden` it does not await, so
the internal `await` costs nothing; on `didRequestAppExit` it does, bounded
by the timeout.

Notes for the executor:

- `SnapshotQueue` lives in `sync/data/` — it is this feature's own
  component, so the new dependency edge points inward, not outward.
- The queue is process-lifetime, not per-session: it is a plain constructor
  field, never part of a `SyncActivation`.
- Flush first even when suspended. Signing out must not cost an edit.
- `SyncSkipReason` needs a `timedOut` case (or reuse an existing one only if
  it reads honestly in a log). Adding one means checking its exhaustive
  `switch` sites.
- Keep `App`'s own `snapshotQueue` field: `resumeScheduled()` still runs
  from the post-frame callback.

# Files to Modify

| File | Change |
| --- | --- |
| `frontend/lib/sync/sync_module.dart` | takes `SnapshotQueue` and `exitPushTimeout`; adds `deliverOnTheWayOut()` |
| `frontend/lib/sync/domain/sync_outcome.dart` | `SyncSkipReason.timedOut` |
| `frontend/lib/app.dart` | passes the queue to `SyncModule`; `onLeaving: _syncModule.deliverOnTheWayOut` |
| `frontend/test/support/test_harness.dart` | new required arg — `snapshotQueue` is already in scope at line 48 |
| `frontend/test/sync/sync_module_test.dart` | new arg (queue already in scope) + a new group |
| `frontend/test/app_test.dart` | the wiring assertion |
| `doc/adr/0021-foreground-sync-and-best-effort-delivery.md` | a Revisions entry: the exit attempt is built, and the desktop exit is the awaited, bounded one |
| `frontend/doc/architecture.md` | lines 265-268, 334-338 and 400-402 currently say the push half is not built |

`OnLeavingForeground`, `SyncScheduler`, `SyncEngine` and `SnapshotQueue` are
not touched.

# Task Checklist

1. Add `SyncSkipReason.timedOut` and fix any exhaustive switch it breaks.
2. Give `SyncModule` the queue, the timeout and `deliverOnTheWayOut()`.
3. Rewire `app.dart`.
4. Fix the two test construction sites so the suite compiles.
5. Tests in `test/sync/sync_module_test.dart`, group "on the way out":
   - an edit still in the debounce buffer reaches the server when the app
     leaves — which only passes if the flush ran before the push;
   - a server that never answers is abandoned at the timeout rather than
     waited on, and the call completes normally;
   - a push that fails leaves its queue rows in `queuedSnapshots()`;
   - leaving while signed out flushes the queue, builds no client and
     reports a skipped precondition rather than throwing;
   - calling it twice for one exit pushes once.
6. Test in `test/app_test.dart`: drive the binding to `hidden` and expect a
   `SyncSkipped` on `harness.syncModule.outcomes` — the harness module is
   suspended, so an outcome at all proves `app.dart` hands over the module's
   method and not the queue's. Mutation-check it by reverting the wire.
7. `fvm flutter analyze` and `fvm flutter test`; run the live-backend suite
   against a real backend if one can be started.
8. ADR-0021 revision and `frontend/doc/architecture.md`, in the same pass.
9. `40-log.md` as you go; `50-result.md` at the end.

# Risks

- **`Future.timeout` abandons, it does not cancel.** The flush keeps running
  after the timeout and still publishes its outcome. Harmless — `_flush`
  catches everything, so there is no unhandled async error, and on the
  desktop path the process is leaving anyway. Do not try to cancel it.
- **Two calls for one exit** (`hidden`, then an exit request). `flushAll` is
  already idempotent and `syncNow()` joins the flush in flight, so this is
  safe by construction — but it is what the second-to-last test pins.
- **A required constructor argument breaks compilation in two test files**
  before it breaks anything else. Expected; both already hold a queue.
- **Do not let the timeout become a failure.** A timed-out exit push is a
  normal outcome on a best-effort path; logging it at severe would train
  everyone to ignore severe.
- **Widening scope.** `F040` owns reliable delivery and `U006` owns the
  closing tab. Neither is this task.
