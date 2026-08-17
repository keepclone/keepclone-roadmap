# Implementation Plan

## Analysis

The concern is cross-cutting and the codebase already has exactly one
choke point for it: every authenticated call, sync and account alike, goes
through `ApiClient._sendRaw`. What was missing is not a place to detect a
rejection but a place to *own* one, and `T002` supplied the pattern —
a module that follows `AuthService.session` and builds and releases the
per-session stack behind it.

So this is two changes that meet in the middle. The boundary learns to
recognise a refused token and raise it; `auth/` becomes the module that
owns the reaction and hands out the only clients that carry it.

Three constraints shape the detail:

- **A 401 is not evidence on its own.** The backend has two sources
  (`SecurityConfig` for a token it does not accept, `ApiExceptionHandler`
  for `invalid_api_key` at enrolment), and the *client* manufactures a
  third in `SyncApiClient._requireToken`. Only the first is a revocation.
  The test that separates them is whether the request carried a bearer
  token, which `_sendRaw` has in hand.
- **Local data and the keyring must survive.** `signOutAfterRevocation`
  clears the session and nothing else, and that is promised in
  `doc/recovery.md:113-116`. The boundary calls it and stops; it must not
  grow a second effect.
- **The classifier is about to be shared.** `F043` and `F044` are `ready`
  in this milestone and both extend `SyncScheduler._classify`. Leaving the
  session case named `SyncRejected` would hand `F043` a word that means
  something else.

## Implementation Strategy

Bottom-up, so each step compiles against the last: boundary, then the
module that installs it, then the callers, then the sync classifier, then
the composition root.

### 1. The boundary — `core/network/api_client.dart`

```dart
/// A 401 on a request that carried this device's token.
///
/// The session is gone rather than the call being wrong, which is why it
/// has a type: callers recognise it without re-deriving it from a status
/// code, and a 401 from anywhere else stays an ordinary [ApiException].
final class SessionRejected extends ApiException { ... }

class ApiClient {
  ApiClient({required Uri baseUrl, http.Client? httpClient,
             Future<void> Function()? onSessionRejected});
}
```

In `_sendRaw`, where the `>= 400` branch already builds an `ApiException`:
if `isUnauthorized && token != null`, fire the callback and throw
`SessionRejected` instead. `isUnauthorized` is read here and nowhere else
in `lib/`.

The callback is fired and not awaited — it is a state transition, not part
of this call's result, and the caller still gets its exception.

### 2. The owner — `auth/auth_module.dart` (new)

`AuthModule implements Module`, mirroring `SyncModule`:

```dart
AuthModule({required AuthService authService,
            ApiClient Function(Uri, Future<void> Function()) createApiClient
                = _httpApiClient});

ApiClient authenticatedClient(Uri baseUrl);   // installs the hook, once
AccountApiClient? get accountApi;             // null while signed out
List<SingleChildWidget> get providers;        // AuthService + itself
void dispose();
```

It listens to `authService.session`, and on a change closes the previous
`ApiClient` and builds a new pair when there is a session. Keyed on the
token like `SyncModule`, so a rebuild only happens when the identity
actually changes.

### 3. The callers

- `devices_screen.dart` — drop `_api`, `_account` and `dispose`'s
  `_api.close()`; read `context.read<AuthModule>().accountApi` at each use.
  Null means the session has just gone and the gate is replacing this
  screen: return, with the reason in a comment.
- `recovery_kit_banner.dart` — same, and the `finally` stops closing a
  client it no longer owns.

### 4. The sync path

- `sync_api_client.dart` — `_requireToken` throws `MissingToken`, a plain
  exception with a doc comment saying why it is *not* an `ApiException`.
- `sync_outcome.dart` — `SyncRejected` → `SyncSessionRejected`, with the
  doc comment naming what it is not.
- `sync_scheduler.dart` — `_classify` branches on type. `MissingToken`
  first (it is not an `ApiException`, so it would otherwise fall through
  to `SyncFailed`), then the existing `ApiException` branch with
  `SessionRejected` in place of the `isUnauthorized` test.
- `sync_module.dart` — `createApiClient` required; `onSessionRejected`,
  `_outcomes` and `_onOutcome` deleted.

### 5. The composition root — `app.dart`

`AuthModule` first, then `SyncModule(createApiClient:
_authModule.authenticatedClient, …)`. Both modules' `providers` spread into
the existing `MultiProvider`; both disposed.

## Files to Modify

| File | Change |
| --- | --- |
| `core/network/api_client.dart` | `SessionRejected`, `onSessionRejected`, the one `isUnauthorized` read |
| `auth/auth_module.dart` | **new** — owns the hook and the session's clients |
| `auth/presentation/devices_screen.dart` | reads the module's client |
| `auth/presentation/recovery_kit_banner.dart` | reads the module's client |
| `auth/presentation/account_screen.dart` | outcome rename |
| `sync/data/sync_api_client.dart` | `MissingToken` replaces the fake 401 |
| `sync/domain/sync_outcome.dart` | `SyncSessionRejected` |
| `sync/domain/sync_scheduler.dart` | `_classify` on types only |
| `sync/sync_module.dart` | required factory; reaction deleted |
| `app.dart` | constructs and wires both modules |
| `frontend/doc/architecture.md` | Auth section: the boundary, not the defect |
| `test/auth/auth_module_test.dart` | **new** |
| `test/sync/sync_module_test.dart`, `test/sync/sync_scheduler_test.dart`, `test/support/test_harness.dart` | changed constructors |

## Task Checklist

- [ ] `SessionRejected` + `onSessionRejected` in `ApiClient`
- [ ] `AuthModule`, with the session-scoped client pair
- [ ] `devices_screen`, `recovery_kit_banner` read it
- [ ] `MissingToken` in `SyncApiClient`
- [ ] `SyncSessionRejected`; `_classify` on types
- [ ] `SyncModule`: required factory, reaction deleted
- [ ] `app.dart` wires both modules
- [ ] `auth_module_test.dart`: 401 on `/auth/devices` clears session, keeps
      keyring; enrolment 401 clears nothing; client follows session
- [ ] existing sync and widget tests updated
- [ ] Auth section of `frontend/doc/architecture.md`
- [ ] `fvm flutter analyze` clean, `fvm flutter test` green

## Risks

- **Two modules now listen to the same `ValueNotifier`.** Listener order
  is registration order, so `AuthModule` (built first) rebuilds its client
  before `SyncModule` reacts. Nothing depends on the order today, but the
  ordering is worth stating rather than discovering.
- **A rejection fires the hook from inside a call the caller is still
  awaiting.** `signOutAfterRevocation` clears the session, which suspends
  the sync stack — while a flush is in flight on it. `SyncScheduler`
  already handles exactly this: `_publish` drops an outcome whose stack is
  no longer `_active`, so the in-flight flush reports `SyncSkipped` rather
  than acting on a world that has gone. Not awaiting the callback is what
  keeps that path unchanged.
- **`TestHarness` has no `AuthService`.** `RecoveryKitBanner` reads the
  module only inside `_showKit`, which no existing test taps, so the
  harness needs the new provider only if a test drives that path. Prefer
  covering the 401 against `AuthModule` directly over widening the
  harness.
- **Making `createApiClient` required is a breaking constructor change**
  for every `SyncModule` construction in tests. That is the point — it is
  what stops an unhooked client being built by omission — but it is churn
  the diff has to carry.
