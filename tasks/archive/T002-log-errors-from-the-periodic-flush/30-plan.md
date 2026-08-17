# Analysis

Position 4 of 36 in the v1 execution order, and the first client-side task:
`T014`, `F039` and `F001` all name the component this creates.

Today the whole concern is four fields and two methods on a widget state
(`app.dart:135-187`). The extraction is mostly mechanical; what needs care
is the *lifetime*, because the sync stack cannot exist before a session
(`ApiClient` needs `session.serverUrl`, the codec needs the keyring) and
must not outlive one. That is why the work splits in two: a module that
owns the per-session stack, and a scheduler that owns only the loop.

Three facts from the code shape the design:

- `ApiClient` converts *every* transport failure into an `ApiException`
  with a null `statusCode` (`api_client.dart:89-94`). "Offline" is
  therefore `statusCode == null`, and needs no new exception type.
- `ApiClient` accepts an injected `http.Client`, so an injected
  `ApiClient Function(Uri)` gives tests a full stack over
  `package:http/testing.dart`'s `MockClient` without faking the transport.
- No widget test asserts anything about syncing; they only need the
  provider to exist. The harness can hold a suspended `SyncModule`.

# Implementation Strategy

## 1. `sync/domain/sync_activation.dart`

The precondition, materialized. The scheduler subscribes to it instead of
polling a getter, so a suspension stops the loop entirely and the next
activation starts it again.

```dart
sealed class SyncActivation {}

/// A session and a keyring exist, so [engine] may run.
final class SyncActive extends SyncActivation {
  const SyncActive({required this.engine, required this.release});
  final SyncEngine engine;

  /// Releases the stack behind [engine]. Called by whoever holds it, once
  /// no flush is using it.
  final Future<void> Function() release;
}

/// No session, or no keyring: nothing may run.
final class SyncSuspended extends SyncActivation {
  const SyncSuspended();
}
```

`release` lives here deliberately. The `ApiClient` must not close while a
flush is in flight, and the component holding the stack is the only one
that knows when that is — handing the hook along with the engine removes
the cross-component ordering there is otherwise no way to get right.

This type is also `F031`'s seam: a locked device gets an activation that
permits pull and not push, and neither `app.dart` nor any caller learns
about it.

## 2. `sync/domain/sync_outcome.dart`

What one attempt did — the scheduler's classification of the failure
policy, and what `F001` will later render.

```dart
sealed class SyncOutcome {}
final class SyncCompleted extends SyncOutcome {}
final class SyncUnreachable extends SyncOutcome {}   // expected, quiet
final class SyncRejected extends SyncOutcome {}      // 401
final class SyncSkipped extends SyncOutcome {
  const SyncSkipped(this.reason);
  final SyncSkipReason reason;
}
final class SyncFailed extends SyncOutcome {
  const SyncFailed(this.error, this.stackTrace);
  final Object error;
  final StackTrace stackTrace;
}

enum SyncSkipReason { suspended, alreadyRunning, disposed }
```

## 3. `sync/domain/sync_scheduler.dart`

```dart
class SyncScheduler {
  SyncScheduler({
    required Stream<SyncActivation> activation,
    Duration interval = const Duration(seconds: 5),
    Logger? logger,
  });

  /// What each attempt did. Broadcast; `SyncModule` republishes it.
  Stream<SyncOutcome> get outcomes;

  /// Flushes now, joining a flush already in flight rather than starting a
  /// second. Returns what that flush did, including a [SyncSkipped] when a
  /// precondition does not hold.
  Future<SyncOutcome> syncNow();

  Future<void> dispose();
}
```

State is four fields and they are the four preconditions: `_engine` (a
session and a keyring exist), `_inFlight` (no flush running), `_disposed`,
and `_timer`. A tick that fails one emits `SyncSkipped` and returns; it is
never queued.

Handling activations must be serialised — releasing a stack awaits an
in-flight flush, and a re-enrolment emits `SyncSuspended` then `SyncActive`
back to back. Chain them (`_pending = _pending.then(...)`) rather than
letting two handlers interleave.

The failure policy is one `catch`:

```dart
} on Object catch (error, stackTrace) {
  final outcome = _classify(error);
  if (outcome is SyncFailed) {
    _logger.severe('sync failed', error, stackTrace);
  } else if (outcome is SyncUnreachable) {
    _logger.fine('server unreachable: $error');
  }
  return _publish(outcome);
}
```

`_classify` reads `ApiException.statusCode == null` as unreachable and
`isUnauthorized` as rejected; everything else — `SyncCodecException`, the
`StateError` from `settingsRecordId` with no keyring, anything out of the
purge loop — is `SyncFailed`. That is the original finding, fixed.

`_publish` drops an outcome belonging to a stack already released, so a
flush finishing after teardown neither logs at severe nor reaches a
listener. `dispose()` awaits `_inFlight` before completing.

## 4. `core/module.dart` and `sync/sync_module.dart`

The interface first, unchanged from
[ADR-0022](../../../adr/0022-features-are-modules.md):

```dart
abstract class Module {
  List<SingleChildWidget> get providers;
  void dispose();
}
```

```dart
class SyncModule implements Module {
  SyncModule({
    required ValueListenable<Session?> session,
    required Keyring? Function() keyring,
    required CryptoSuite cryptoSuite,
    required SyncRepository syncRepository,
    required SettingsRepository settingsRepository,
    required Future<void> Function() onSessionRejected,
    ApiClient Function(Uri baseUrl) createApiClient = _httpApiClient,
    Duration interval = const Duration(seconds: 5),
  });

  @override
  late final List<SingleChildWidget> providers;   // [Provider.value(this)]

  Stream<SyncOutcome> get outcomes;
  Future<SyncOutcome> syncNow();

  @override
  void dispose();
}
```

The constructor builds the scheduler, fills `providers`, and subscribes to
`session` with whatever it already holds — `main.dart` restores a session
before `runApp`, so a returning user must not wait for a transition that
already happened.

`dispose()` is `void` because the interface says so; it starts the
scheduler's teardown without blocking the widget tree. `SyncScheduler`
keeps a `Future<void> dispose()` so a test can await it.

It listens to `session`, and on each change compares `session.token` with
the active one — the same identity `app.dart:88` keys the widget on today.
Unchanged: nothing happens. Gone or different: emit `SyncSuspended`, then,
if a session and keyring exist, assemble and emit `SyncActive`:

```
createApiClient(session.serverUrl)
  -> SyncApiClient(api, tokenProvider: () async => session.value?.token)
  -> Aead1SyncCodec(suite: cryptoSuite, keyring: keyring)
  -> HttpSyncTransport(apiClient, codec)
  -> SyncEngine(syncRepository, settingsRepository, transport)
```

The token stays a callback, as it is today (`sync_api_client.dart:5-16`).
`release` closes the `ApiClient`. `syncNow()` delegates to the scheduler.
The module subscribes to `outcomes` itself and calls `onSessionRejected`
on a `SyncRejected` — the one reaction that leaves the feature, wired where
auth is already named, and the branch `T014` deletes.

The keyring is read through a callback rather than captured, because
`AuthService` exposes a plain getter. Note in its doc comment that `F031`
will need it observable.

## 5. Rewire

`app.dart` becomes a `StatefulWidget`: `initState` builds `SyncModule` from
what `main.dart` already passes it; `dispose` disposes it; `build` spreads
`syncModule.providers` into the existing `MultiProvider` above
`MaterialApp`. `_SignedInApp` drops its `State` entirely — no timer, no
`ApiClient`, no `_flush`, no `codec` parameter — and becomes a
`StatelessWidget` that still carries `ValueKey(session.token)` and provides
the repositories and `NotesListCubit`.

`SyncEngine` leaves the provider context. `NotesListCubit` takes
`SyncModule`; `account_screen.dart:39` reads it and keeps its snackbar, now
driven by the outcome rather than a caught exception — offline should read
as offline.

Only `sync` becomes a module here. Turning `notes`, `auth` and `settings`
into modules is the same shape applied four more times and is not this
task; `main.dart` keeps building their repositories as it does today.

# Files to Modify

| File | Change |
|---|---|
| `core/module.dart` | new: the `Module` interface ([ADR-0022](../../../adr/0022-features-are-modules.md)) |
| `sync/sync_module.dart` | new |
| `sync/domain/sync_activation.dart` | new |
| `sync/domain/sync_outcome.dart` | new |
| `sync/domain/sync_scheduler.dart` | new |
| `app.dart` | stateful root, spreads `SyncModule.providers`; `_SignedInApp` loses its state class, the codec and the timer |
| `notes/presentation/notes_list/notes_list_cubit.dart:25,49,141` | takes `SyncModule` |
| `auth/presentation/account_screen.dart:39` | `syncNow()`, snackbar from the outcome |
| `auth/domain/auth_service.dart:57-64,66-72` | doc comments: sync is a second subscriber; `keyring` is not observable and `F031` will need it to be |
| `test/support/test_harness.dart:71-121` | provides a suspended `SyncModule` instead of a `SyncEngine` |
| `test/sync/sync_scheduler_test.dart` | new |
| `test/sync/sync_module_test.dart` | new |
| `frontend/doc/architecture.md:222-226` | replace the "Today the timer lives in `app.dart`" paragraph |

# Task Checklist

- [x] `SyncActivation` and `SyncOutcome`, with the `F031` seam documented
      on the activation.
- [x] `SyncScheduler`: interval, timer, in-flight guard, four explicit
      preconditions, serialised activation handling, one failure policy,
      `syncNow` that joins, `dispose` that awaits.
- [x] `core/module.dart`, then `SyncModule implements Module`: `providers`
      carrying itself, assembly on the auth state, `release` closing the
      client, `outcomes`, `syncNow`, `onSessionRejected` on `SyncRejected`.
- [x] Rewire `app.dart`, the two callers and the test harness; `SyncEngine`
      leaves the provider context.
- [x] `test/sync/sync_scheduler_test.dart` with `fake_async`: a throwing
      step is logged at severe and published as `SyncFailed`; a flush
      slower than the interval produces one flush, not two; an
      `ApiException` with no status code stays quiet; suspension stops the
      loop and a later activation restarts it; an outcome arriving after
      release is dropped; `dispose` waits for the in-flight flush.
- [x] `test/sync/sync_module_test.dart`: a session arriving assembles and
      starts; a session going null suspends and closes the client;
      `syncNow` with no session returns `SyncSkipped(suspended)`; a 401
      calls `onSessionRejected` once.
- [x] Update the Sync section of `frontend/doc/architecture.md` and the two
      `AuthService` doc comments.
- [x] `fvm flutter analyze` clean, `fvm flutter test` green, `fvm dart
      format .`.

# Risks

- **Scope creep into `SyncEngine`.** The engine is not split into pull and
  push here, and gains nothing. If a change to it looks necessary, that is
  a signal the activation seam was drawn wrong — revisit that instead.
- **Test teardown.** The scheduler holds a periodic timer, and
  `test_harness.dart`'s ordering comment exists because of exactly that
  class of failure. Every test must `dispose()` the scheduler or domain,
  and the widget-test harness must not hold an *active* domain.
- **A broadcast stream with no listener drops events.** The scheduler
  subscribes to activations in its constructor and `SyncModule` emits only
  from `start()` onward; keep that order, and give `outcomes` no
  expectation of replay.
- **Overlap with `T014`.** This task leaves the `ApiClient` created through
  an injected factory and the 401 reaction inside `SyncModule`. `T014`
  moves both; neither should be pre-empted here.
- **`F031` reads this design as its precondition.** If the keyring guard
  ends up anywhere other than the activation, say so in `40-log.md` — that
  is a change to what `F031` assumes.
