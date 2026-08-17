# Result

## Commit

```
feat(frontend): handle a rejected token once, at the API boundary
```

## Summary

A refused session token is now one state transition, raised in
`ApiClient._sendRaw` and published through `AuthService.session`. Every
authenticated call in the app — the four `/auth` and `/account` endpoints
as well as every `/sync` call — ends with the device on the sign-in gate
and its local data intact, and no screen takes part.

`auth/` became a module (`doc/adr/0022-features-are-modules.md`). It owns
the session's authenticated `ApiClient` and the `AccountApiClient` over it,
and `AuthModule.authenticatedClient` is the only expression in `lib/` that
installs the hook. `SyncModule` takes that method as its client factory
rather than holding a revocation policy of its own, which is what makes
"raised once" literal rather than a convention four call sites have to
keep.

No new state was introduced: the gate and the sync stack already react to
`AuthService.session`, so everything downstream follows from it going null.

## Changes

**The boundary** — `core/network/api_client.dart`

- `SessionRejected`, an `ApiException` subclass, is thrown when a 401 comes
  back on a request that **carried a bearer token**. That test is the whole
  distinction: an anonymous 401 (a bad API key at enrolment) stays an
  ordinary `ApiException` and keeps its login-screen message.
- `onSessionRejected` is handed the token that was refused, not just the
  fact. A reply can outlive the session that sent it, and `AuthModule`
  compares it against the current one before acting — without which
  enrolling again while a request was in flight would sign out the session
  just created.
- The callback is fired and not awaited: the transition belongs to the
  session's owner, and the call has failed either way.

**The owner** — `auth/auth_module.dart` (new)

Follows `AuthService.session`; builds the client pair when a session
arrives, closes the previous one on any change and on dispose; publishes
`AuthService` (moved off `app.dart`) and itself.

**The callers**

`DevicesScreen` and `RecoveryKitBanner` no longer construct clients. Both
read `AuthModule.accountApi` per call, which also ends `DevicesScreen`
capturing `session.token` at construction. Both treat `SessionRejected` as
nothing to report — the gate is already replacing them.

**The sync path**

- `SyncApiClient._requireToken` throws `MissingToken` instead of a
  fabricated `ApiException(statusCode: 401)`.
- `SyncRejected` → `SyncSessionRejected`.
- `SyncScheduler._classify` branches on type only; `SyncModule` loses
  `onSessionRejected`, its outcome subscription and `_onOutcome`, and
  `createApiClient` became **required** so an unhooked authenticated client
  cannot be built by omission.

### Two defects found while preparing, both fixed here

**A local condition was wearing a 401.** `SyncApiClient._requireToken`
fabricated `ApiException(statusCode: 401, error: "no_token")` when the
session went null between the sync stack being activated and a flush
reading the token. Nobody had refused anything, yet `_classify` read the
status code, called it a rejection and signed the device out over its own
local state. It is now `MissingToken`, which classifies as
`SyncSkipped(suspended)`. Removing the status-code test removed the case
rather than special-casing it.

**A stale reply could sign out the wrong session.** `SyncScheduler._publish`
used to be the only thing standing between a 401 from an abandoned session
and the current one being cleared. Firing the hook at the boundary bypasses
that guard, so the check moved to where the session's owner is —
`AuthModule._onTokenRejected` — where it is more precise than the
scheduler's ever was, because it compares tokens rather than stack
identity.

### Scope added during preparation, with the user

`SyncRejected` was renamed rather than merely narrowed. The user pushed
back on tightening it, on the grounds that a record can be rejected
permanently for reasons unrelated to auth, and asked whether tasks exist to
build `ADR-0028`. They do: **`F043`** (outbox gate and permanent
rejections) and **`F044`** (API version negotiation), both `ready`, both in
`v1`, and both adding outcomes to this same classifier — a per-row
permanent rejection and a 426 that blames no row. Nothing today breaks,
since `_classify` was the only producer, but the generic name was held by
the narrowest of three meanings. Neither task's prompt or plan references
the old name, so neither was invalidated and neither was touched.

## Tests

`fvm flutter analyze` clean. `fvm flutter test`: **283 passed, 8 skipped** —
the skips are `test/integration/live_backend_sync_test.dart`, which
self-skips with no backend at `localhost:8080`.

New — `test/auth/auth_module_test.dart`, driving a real `ApiClient` over a
fake `http.Client` so that a hook which was never installed would fail:

- a 401 on `/auth/devices` ends the session (the non-sync endpoint the
  acceptance criteria ask for)
- the keyring survives it — `clearCount` is 0 and `keyring` is non-null
- a 401 on a request carrying no token clears nothing and is not a
  `SessionRejected`
- a 401 for a token the device has already replaced leaves the new session
  alone
- the account client follows the session, and its predecessor is closed
- signing out leaves no client behind

Changed:

- `sync_scheduler_test.dart` — the rejection case now drives
  `SessionRejected`, plus two new cases: a bare 401 the boundary did not
  raise is an ordinary `SyncFailed`, and `MissingToken` is a skipped flush.
- `sync_module_test.dart` — the fixture stands in for
  `AuthModule.authenticatedClient`; "a refused token signs the device out,
  once" still holds, now through the client rather than the outcome.
- `http_sync_transport_test.dart` — "without a token" expects
  `MissingToken`; the rejected push expects `SessionRejected`.
- `test_harness.dart` — its `createApiClient` throws, since a presentation
  test reaching the network is a wiring mistake rather than a slow test.

## Documentation

`frontend/doc/architecture.md`:

- **Auth** — the paragraph describing the defect and naming this task is
  replaced by the boundary: the transition, why the status code is not the
  test, the stale-reply case, and the two things a revocation deliberately
  does not do.
- **Sync** — the failure policy now says every branch tests a type; the
  outcome rename is explained by naming `F043` and `F044`.
- **Layers** — two modules now, in dependency order.
- **Testing** — `AuthModule` added to the list.

`AuthService.session`'s doc comment now names its three subscribers, and
`app.dart`'s names both modules.

**No ADR changes.** The ADRs were checked and are silent on how the client
types a refused token — `ADR-0003` states the client-wide obligation, which
this implements as written for the first time.

## Follow-up

Nothing is left open in this task. Three things it deliberately did not do:

- **The gate does not explain itself.** Landing on the login screen with no
  message is a silent state change; the message is `F001`'s UX work and
  what becomes of unsynced edits after re-login is `F012`.
- **`F043`'s permanent axis was not built.** `_classify` still has no
  permanent-vs-temporary distinction, so a size-cap 400 remains a
  `SyncFailed` replayed every tick. That is `F043`'s finding and its work.
- **`notes` and `settings` are still not modules.** `main.dart` builds
  their repositories directly, as before.
