# Execution Prompt

Read `10-description.md` first, and its **Decisions** section in particular:
every design fork on this task was put to the user and answered on
2026-08-03. Do not reopen one. `30-plan.md` has the concrete shapes.

Extract the periodic flush out of `frontend/lib/app.dart` into a module and
a scheduler:

- `frontend/lib/core/module.dart` — the `Module` interface from
  `doc/adr/0022-features-are-modules.md`: `List<SingleChildWidget> get
  providers` and `void dispose()`. This is the repository's first module,
  so it sets the shape the other features copy.
- `frontend/lib/sync/sync_module.dart` — `SyncModule implements Module`.
  It takes what it needs as constructor arguments, listens to
  `AuthService.session`, assembles the per-session stack (`ApiClient` from
  an injected `ApiClient Function(Uri)` factory → `SyncApiClient` →
  `Aead1SyncCodec` → `HttpSyncTransport` → `SyncEngine`) when a session and
  a keyring exist, releases it and closes the client when they go, exposes
  `syncNow()`, publishes each attempt's outcome as a broadcast stream, and
  puts itself on the provider context through `providers`.
- `frontend/lib/sync/domain/sync_scheduler.dart` — the interval, the timer,
  the in-flight guard, the preconditions and the failure policy.
  Constructor injection only; it builds nothing. It subscribes to a
  `Stream<SyncActivation>` and starts and stops its loop on it.

Then rewire: `app.dart` becomes a `StatefulWidget` that constructs
`SyncModule`, spreads its `providers` into the existing `MultiProvider`,
disposes it, and holds no sync logic — no timer, no codec, no `ApiClient`,
no `_flush`. `_SignedInApp` loses its state class.
`account_screen.dart:39` and `notes_list_cubit.dart:141` call
`SyncModule.syncNow()`; `SyncEngine` stops being on the provider context,
here and in `test/support/test_harness.dart`.

Failure policy, in the scheduler and only there: an `ApiException` with a
null `statusCode` is the server being unreachable and stays quiet; a 401
becomes a rejection outcome that `SyncModule` turns into
`authService.signOutAfterRevocation()`; everything else — `SyncCodecException`
from encode, a `StateError` from `settingsRecordId`, anything from the trash
purge loop — is logged at severe with its error and stack. Nothing is
swallowed, which is the finding this task started from.

Tests are the point of the extraction: exercise both components directly
with fakes, no widget tree. Cover a throwing sync step, overlapping ticks,
a session arriving and going null, and `syncNow` with no session. Use
`package:checks`, hand-written fakes, and `fake_async` for the timer.

Update the Sync section of `frontend/doc/architecture.md`: its "Today the
timer lives in `app.dart`" paragraph (`:222-226`) becomes false with this
change. While there, `AuthService.session`'s doc comment says it is a
`ValueListenable` "so the widget tree can react" — sync is its second
subscriber now.

No ADR changes. Run `fvm flutter analyze` (must be clean) and
`fvm flutter test`, and report failures with their output.
