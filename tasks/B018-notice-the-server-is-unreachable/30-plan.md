# Plan

## Analysis

**One request, two phases, and neither is bounded.**
`ApiClient._sendRaw` (`frontend/lib/core/network/api_client.dart:154-181`)
awaits `_httpClient.send(request)` and then `http.Response.fromStream(...)`,
both without a timeout, and turns anything thrown into an `ApiException`
with a null status. `classifySyncFailure` reads a null status as
`SyncFailure.unreachable` (`sync/domain/sync_failure.dart:53-66`), which
`SyncScheduler._classify` publishes as `SyncUnreachable`, which is the only
thing that sets `SyncStatusTracker._offline`
(`sync/domain/sync_status_tracker.dart:126-143`). So the whole chain is
already correct and already typed — it simply cannot fire until the
platform gives up, measured at 2 m 10 s against a blackholed address.

`send` completes when the response *headers* arrive; `fromStream` completes
when the body has been read. The failure this task is about — a route that
drops packets — can only ever happen in the first phase, and the first
phase's duration is independent of how large the answer is. That asymmetry
is what lets one bound be aggressive and the other generous.

**Every caller is behind this one method.** `_send`, `getJsonList` and
`delete` all funnel into `_sendRaw`, and every specific client — 
`AuthApiClient`, `AccountApiClient`, `SyncApiClient` — holds an `ApiClient`
rather than an `http.Client`. Three construction sites exist:
`auth/auth_module.dart:186-193`, and the two default factories in
`auth/domain/auth_service.dart:41` and `:49`. `SyncModule` does not build
one; it is handed `createApiClient` (`sync/sync_module.dart:52`), which
`AuthModule` supplies.

**The status is only re-read when an attempt publishes an outcome.**
`SyncStatusTracker._onOutcome` enqueues a `_read()` for every outcome
including `SyncSkipped`, and `_onUpdateRequired` is the only other trigger.
Nothing tells it that a row appeared. `SnapshotQueue.flush`
(`sync/data/snapshot_queue.dart:150-175`) is where a debounced edit becomes
a `recordSnapshots` row, and `pendingChangeCount` counts exactly that table
(`sync/data/sync_repository.dart:203-207`). `SyncModule` already owns both
sides — it holds the queue (`sync_module.dart:104`) and builds the tracker
(`:76-82`) — and already exposes `refreshStatus()`.

## Implementation Strategy

**Two injected budgets on `ApiClient`, applied in `_sendRaw`.**

```dart
final streamed = await _httpClient.send(request).timeout(_headersTimeout);
response = await http.Response.fromStream(streamed).timeout(_bodyTimeout);
```

A `TimeoutException` is not an `ApiException`, so it must land inside the
existing `try` and come out as the same nulled-status `ApiException` every
other transport failure does — otherwise `classifySyncFailure` returns
`defect` and the status goes amber instead of quiet, which would undo
`F001`.

The defaults live beside the client as named constants:

```dart
const defaultHeadersTimeout = Duration(seconds: 10);
const defaultBodyTimeout = Duration(seconds: 20);
```

**Corrected during execution.** This plan carried a `kIsWeb` conditional
widening the headers bound to 30 s on the web, on the belief that
`BrowserClient` buffers the whole response before completing `send`, and told
the executor to verify that against the installed `package:http` first. In
1.6.0 it does not: `BrowserClient.send` awaits `fetch`, which resolves at the
response headers, and hands back a body read lazily from the stream reader —
so both phases exist on the web exactly as they do off it. The conditional is
gone and the two numbers apply everywhere. See `40-log.md`.

Shapes rejected:

- *A single total budget.* One number has to serve both phases, so it is
  either too tight for a large page or too loose to notice a dead route in
  seconds. The split costs one field.
- *`HttpClient.connectionTimeout` via `dart:io`.* A true connect timeout,
  but it needs a conditional import and an `IOClient` in production only,
  and it leaves web with nothing. The headers bound is the portable
  approximation and covers more (server think time, not just connect).
- *A `TimeoutClient` decorator around `http.Client`.* Moves the bound to
  every construction site instead of the one place all calls already pass
  through, and `ApiClient` is that place.

**The nudge is a callback, not a stream.** `SnapshotQueue` gains an
`onQueued` hook installed the way `assembleWith` and `debounceWith` already
are (`snapshot_queue.dart:100-112`) — the queue outlives every module, so it
cannot take a collaborator in its constructor. `SyncModule` installs
`refreshStatus`. Fired after the transaction commits, and only when a row
was actually written (`payload == null` writes nothing).

Rejected: watching `recordSnapshots` with a drift stream. It is the more
obvious shape and the tracker would fold it in, but the tracker's reads are
serialised through `_enqueue` on purpose and a second asynchronous source
into that chain buys a rebuild storm on every outbox write, including the
ones sync itself makes while draining.

## Files to Modify

| File | Why |
| --- | --- |
| `frontend/lib/core/network/api_client.dart` | the two budgets: fields, constructor parameters on all three constructors, and the two `.timeout(...)` calls in `_sendRaw` |
| `frontend/lib/core/network/api_timeouts.dart` *(new)* | the two default constants and the `kIsWeb` reasoning, so the numbers are not repeated at three construction sites |
| ~~`frontend/lib/auth/auth_module.dart`~~ | *not changed*: the defaults live on `ApiClient`'s constructors, so the three construction sites inherit them by saying nothing — which is what the constants file is for |
| ~~`frontend/lib/auth/domain/auth_service.dart`~~ | *not changed*, same reason |
| `frontend/lib/sync/data/snapshot_queue.dart` | `onQueuedWith(...)` installer, fired after a row is committed |
| `frontend/lib/sync/sync_module.dart` | install `refreshStatus` as the queue's `onQueued` |
| `frontend/test/core/api_client_test.dart` | a client that never answers, and one that answers headers then stalls the body |
| `frontend/test/sync/snapshot_queue_test.dart` | the hook fires once per committed row and not when nothing was written |
| `frontend/test/sync/sync_module_test.dart` | an edit reaching the outbox refreshes the status without a tick |
| `frontend/doc/architecture/sync-status.md` | the sentence about how long a fact takes to arrive |
| `doc/adr/0021-foreground-sync-and-best-effort-delivery.md` | its revision note says `ApiClient` sets no request timeout; it now does |

## Task Checklist

1. Add `frontend/lib/core/network/api_timeouts.dart` with the two constants
   and why the headers one is `kIsWeb`-dependent.
2. Give `ApiClient` `headersTimeout` and `bodyTimeout`, defaulted from those
   constants, on `_`, `anonymous` and `authenticated`.
3. Apply both in `_sendRaw`, inside the existing `try`, so a
   `TimeoutException` surfaces as the nulled-status `ApiException`.
4. Test with `MockClient`: a request that never completes fails at the
   headers bound; one whose body stalls fails at the body bound; both come
   back as `ApiException` with `statusCode == null`.
5. Assert in a sync test that such a failure classifies as
   `SyncFailure.unreachable` and reaches `SyncStatus.isOffline` — the
   regression this task exists to prevent.
6. Add `onQueuedWith` to `SnapshotQueue`, fired after the insert commits.
7. Install it in `SyncModule` as `refreshStatus`, and test that an edit
   reaching the outbox moves `pendingChanges` with no tick.
8. Update `sync-status.md` and the `ADR-0021` revision note.
9. `fvm dart format .`, `fvm flutter analyze`, `fvm flutter test`.

## Boundaries

- **Do not touch `SyncState`, `SyncRemedy`, `SyncSeverity` or
  `SyncStatus.from`.** The three-state model, the 24-hour escalation and
  the quiet treatment of offline are `F001`'s and are being revised by
  `F058` under an ADR. A change here would collide with it.
- **Do not touch `sync_status_icon.dart` or `sync_status_text.dart`.** No
  glyph, colour or sentence changes in this task. If the executor feels the
  urge, that urge is `F058`.
- **Do not change `SyncScheduler._interval`.** The five-second tick is not
  the defect; the transport is. Shortening it would multiply hanging
  attempts rather than end them.
- **Do not change `_exitPushTimeout`** (`sync_module.dart:60`). It bounds a
  different thing — how long the desktop close button waits — and
  `ADR-0021` records why it is two seconds. It stays two seconds even once
  the request underneath it is bounded.
- **Do not add a dependency.** `connectivity_plus` was considered and
  rejected in the description; nothing here needs a package.
- **Do not make the timeout retry.** A bounded failure is reported and the
  next tick tries again; a retry inside `ApiClient` would multiply the
  bound by the retry count and put the two minutes back.
- **`SnapshotQueue` keeps knowing nothing about sync.** The hook is a
  `void Function()` installed by whoever owns both; the queue must not
  import the tracker or the module.

## Definition of done

```sh
cd frontend && fvm dart format .
cd frontend && fvm flutter analyze            # no issues
cd frontend && fvm flutter test               # all green

# the bound exists and is injectable, not hardcoded at the call site
grep -n "headersTimeout\|bodyTimeout" lib/core/network/api_client.dart

# nothing visible changed
git diff --stat -- lib/sync/presentation/    # empty
```

`tool/golden_path_check.py` is unaffected: no schema column and no golden
path step changes. Backend suites are out of scope — nothing on that side
is touched.

## Risks

| Risk | What would show it |
| --- | --- |
| ~~`BrowserClient` is not what the plan assumes, and 30 s on web is either wrong or unnecessary~~ | **it was not.** Read during execution; `fetch` resolves at the headers, so the phases do not collapse on the web and the conditional was dropped |
| A timed-out request leaves its socket open — `.timeout` abandons the future, it does not abort the transport | acceptable and worth a comment: the app's state is honest, and the socket is collected when the platform gives up. Closing the shared `http.Client` would break every other call |
| 20 s is not enough for a first pull page over a slow connection, cutting off a working server | nobody has measured one. A cut-off pull reports as unreachable and retries on the next tick, so it degrades to a slow loop rather than data loss — but if it shows up in use, the number is one constant |
| The nudge fires inside a sync-driven outbox write and causes a refresh storm | `flush` is called from the debounce timer and from an editor closing, not from the drain path; assert the call count in the queue test |
| `TimeoutException` escapes as a `defect` and turns the app bar amber | step 3 and the test in step 5 are exactly this; it is the one way this task could make things worse |
