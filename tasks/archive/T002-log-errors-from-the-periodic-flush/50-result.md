# Result

## Commit

```
refactor(sync): give the periodic flush an owner and preconditions

The interval, the timer, the ApiClient, the SyncEngine and the policy for
a failed sync all lived on a widget state in app.dart, so the feature had
no scope in which to say what must be true before a flush may start. Its
four preconditions were either enforced as a side effect of a widget being
keyed on the session, or not enforced at all -- and because _flush caught
only ApiException, everything else became an unhandled async error with no
handler and no log, every five seconds.

Sync now has two components. SyncScheduler owns the loop: the interval,
the timer, the in-flight guard, the four preconditions and one failure
policy. SyncModule -- the repository's first Module (ADR-0022) -- owns the
per-session stack, assembling it when a session and a keyring exist and
releasing it when either goes. app.dart constructs the module, spreads its
providers and disposes it, and holds no sync logic.

Both components are tested directly, with fakes and no widget tree, which
is what the extraction was for.
```

## Summary

The finding this task started from — unexpected errors from the periodic
flush reaching nobody — is fixed, but not where it was found. Logging at
severe inside `_SignedInAppState` would have written the policy for a failed
sync into the one place it should not live. Extracting the concern first
gave the logging a home and the preconditions somewhere to be declared.

The four preconditions are now explicit and enforced in one place:

| Precondition | Before | Now |
|---|---|---|
| A session exists | the gate unmounting a keyed widget | `SyncActivation`, derived from `AuthService.session` |
| The keyring is loaded | the same gate | the same activation — the seam `F031` widens |
| No flush already running | not enforced at all | `SyncScheduler`'s in-flight guard |
| The scheduler is alive | not enforced at all | `_disposed`, and a `dispose()` that awaits the flush in flight |

Failure policy, in `SyncScheduler` and only there: an `ApiException` with no
status code is the server being unreachable and stays quiet (an expected
state in this project, not an error); a 401 becomes `SyncRejected`, which
`SyncModule` turns into `signOutAfterRevocation`; everything else is logged
at severe with its stack and published. An outcome belonging to a stack that
has already been released is dropped rather than reported — a failure from a
session the user has left is not one anyone can act on.

## Changes

**New**

| File | What |
|---|---|
| `lib/core/module.dart` | the `Module` interface from ADR-0022 — `providers` and `dispose()` |
| `lib/sync/sync_module.dart` | the feature's module: assembly, activation, `syncNow()`, `outcomes`, the 401 reaction |
| `lib/sync/domain/sync_scheduler.dart` | the loop, the guard, the preconditions, the failure policy |
| `lib/sync/domain/sync_activation.dart` | the precondition as a value; `F031`'s seam |
| `lib/sync/domain/sync_outcome.dart` | what one attempt did; what `F001` will render |
| `test/sync/sync_scheduler_test.dart` | 9 tests, `fake_async`, no widget tree |
| `test/sync/sync_module_test.dart` | 6 tests, a real stack over a fake `http.Client` |

**Changed**

- `lib/app.dart` — `StatefulWidget` that builds `SyncModule`, spreads its
  providers and disposes it. No timer, no codec, no `ApiClient`, no
  `_flush`. `_SignedInApp` lost its `State` class entirely.
- `lib/auth/presentation/account_screen.dart` — `SyncModule.syncNow()`;
  the snackbar is driven by the outcome, so offline now reads as offline
  rather than as a failure.
- `lib/notes/presentation/notes_list/notes_list_cubit.dart` — takes
  `SyncModule` instead of `SyncEngine`.
- `lib/auth/domain/auth_service.dart` — doc comments only: `session` has a
  second subscriber now, and `keyring` is not observable, which `F031` will
  have to change.
- `test/support/test_harness.dart` — holds a *suspended* `SyncModule`
  instead of a `SyncEngine`, and disposes it in `tearDownHarness`.
- `pubspec.yaml` — `fake_async` promoted from transitive to a dev
  dependency. Nothing new enters the tree; it arrives with `flutter_test`
  either way. Only the direct import becomes legal.

`SyncEngine` is unchanged and is no longer on the provider context — a
caller reaching it directly would walk around the in-flight guard, which is
the reason the guard is worth owning.

## Tests

`fvm flutter analyze` clean (0 issues). `fvm flutter test`: **253 passing**,
none failing, none skipped — `test/integration/live_backend_sync_test.dart`
found a backend running and exercised the real wire format.

`SyncScheduler` (9): a throwing step is logged at severe and published as
`SyncFailed`; an unreachable server is not; a 401 is published as a
rejection; a flush slower than the interval produces one flush, not two; a
requested sync joins the flush in flight; a suspension stops the loop and a
later activation restarts it; an outcome arriving after release is dropped,
log included; `dispose` does not complete while a flush is in flight;
`syncNow` with no session reports the precondition rather than throwing.

`SyncModule` (6): a restored session assembles the stack and sends a bearer
token to the right host; a session arriving starts sync where there was
none; a session going null suspends it and closes the client; a session with
no keyring assembles nothing at all; a 401 signs the device out exactly
once; disposal closes the client.

## Documentation Updates

- `frontend/doc/architecture.md` — the Sync section's "Today the timer lives
  in `app.dart`" paragraph is replaced by the two components, the
  materialized preconditions, the failure policy and the teardown rule. The
  Layers section no longer says modules are unbuilt. The Testing section
  names both new components.
- **"A few things that bit us"** gained one entry: `await
  subscription.cancel()` never resumes under a fake clock, because with
  nothing to unwind it returns a root-zone pre-completed future. This hung
  `SyncScheduler.dispose()` and would have hung every widget test's
  teardown.

No ADR changes. ADR-0022 described this shape one day before the task ran;
this is its first implementation and it needed no revision.

## Follow-up

Nothing is blocked, and nothing was left out. Three notes for what comes
next:

- **`syncNow()` answers for the activation the scheduler has received.** A
  request in the same turn of the event loop as a sign-in reports
  `SyncSkipped(suspended)`. That falls out of the settled decision that the
  link between the two components is a stream. Real callers are button
  presses, frames later, and the periodic loop covers the gap. Documented
  on the method; revisit only if a caller ever needs the other behaviour.
- **`T014`** replaces the injected `ApiClient Function(Uri)` factory with
  one shared authenticated client and deletes the `SyncRejected` branch from
  `SyncModule`. Both were deliberately left in the shape it expects — a
  one-constructor change here.
- **Only `sync` is a module.** Turning `notes`, `auth` and `settings` into
  modules is the same shape applied three more times and is not this task;
  `main.dart` still builds their repositories directly.
