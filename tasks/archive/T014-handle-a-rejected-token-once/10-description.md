# Handle a rejected token once, at the API boundary

# Abstract

Only the sync flush notices a revoked token

# Context

A token stops working for reasons the client cannot predict: another device
revoked it, or the server signed this one out for inactivity, which
ADR-0003's 2026-08-01 revision made a routine event rather than an
exception — it is load-bearing for tombstone collection. That ADR states
the obligation as a client-wide one: "the client must handle being logged
out by re-authenticating and bootstrapping fresh."

One path honours it, and only one. `SyncScheduler._classify` tests
`isUnauthorized` and returns `SyncRejected` (`sync_scheduler.dart:178-184`);
`SyncModule._onOutcome` turns that outcome into `signOutAfterRevocation`
(`sync_module.dart:191-193`), under a comment that already names this task
as the thing that deletes it. That is the only `isUnauthorized` read in
`lib/`.

Every other authenticated call handles the same 401 as an ordinary error:

- `DevicesScreen._load` puts the message in `_error`, which renders
  full-screen; `_guard` and `_mintKey` show it in a snackbar
  (`devices_screen.dart:53-71, 137-167`).
- `RecoveryKitBanner._showKit` shows it in a snackbar
  (`recovery_kit_banner.dart:54-88`).

The result is user-visible today. Revoking the current device is offered
from the devices screen under the words "This device will be signed out"
(`devices_screen.dart:110-121`); the backend allows it and returns 204
(`DeviceController.revoke`), the screen's own reload is then rejected, and
the user gets `request to /devices failed with 401` where a sign-out was
promised. The app does drop to the gate — but only once the 5-second flush
timer next fires, so the two paths disagree about what just happened.

The concern is cross-cutting, so it belongs in one place that every
authenticated call passes through, rather than in each screen that
remembers to look for it. `ApiClient._sendRaw` is that place today:
everything, sync and account alike, goes through it.

Two things constrain the fix.

**Not every 401 means a revoked token.** The backend has two sources. The
security chain's entry point returns a bare 401 for a bearer token it does
not accept (`SecurityConfig.kt:41-43`), and `ApiExceptionHandler` returns
401 with `error: "invalid_api_key"` when enrolment is offered a bad key
(`ApiExceptionHandler.kt:19-21`). The second arrives on an anonymous
endpoint, during `enrol`, and already has a message on the login screen
(`login_screen.dart:145-147`). Signing anything out for it would be wrong.

**Local data and the keyring must survive.** `signOutAfterRevocation`
clears the session only, deliberately: unsynced notes exist nowhere else
and only the keyring can read them (`auth_service.dart:170-183`). This is
promised to users in `doc/recovery.md:113-116`.

**The reactive authentication state already exists**, so this task
integrates with it rather than building one. `AuthService` holds the session
in a `ValueNotifier` and publishes it as `ValueListenable<Session?>`
(`auth_service.dart:57-64`), and `signOutAfterRevocation` is the transition
to null (`auth_service.dart:180-183`). Its only subscriber today is the
widget tree (`app.dart:71-72`); the other two reads take `.value` at a point
in time (`account_screen.dart:106`, `recovery_kit_banner.dart:57`). Its doc
comment says it is a `ValueListenable` "so the widget tree can react", which
will no longer be the whole story once the sync scheduler from `T002` and
this boundary both depend on it.

That is what keeps the work small. The boundary's whole job is to turn
"the server rejected this session's token" into that one state transition.
Everything downstream already follows from it: the gate swaps to the login
screen because it listens, and the scheduler stops for the same reason once
`T002` makes it a subscriber. No screen needs a revocation code path, and
this task adds no new state.

**Why it depended on `T002`.** The encapsulation came first, the detail
second. Until the scheduler owned the periodic flush, the only place that
reacted to a rejected token was a method on a widget state, and integrating
with a widget is not integrating with the authentication state. `T002`
(done) also removed the failure this task would otherwise have had to work
around: with the scheduler stopping on the transition to null, a rejected
token no longer reaches a five-second loop that logs it at severe.

**The status code is too blunt a test, in both directions.** Two findings
made while preparing this, neither of which the flush-era description could
see:

- `SyncApiClient._requireToken` fabricates a *local*
  `ApiException(statusCode: 401, error: "no_token")` when the token
  provider comes back null (`sync_api_client.dart:66-74`). Nothing was
  refused by anyone — the session went null between the stack being
  activated and the flush reading the token — yet `_classify` reads 401 and
  calls it a rejection, which signs the device out over its own local
  state. Testing what the *server* said, rather than what a status code
  says, removes the case rather than special-casing it.
- `SyncRejected` will not keep meaning what it says. `ADR-0028` §3 gives
  this same classifier a permanent-vs-temporary axis, where a 4xx that says
  *this row* will never be accepted — the record size cap is the first —
  holds the row rather than blaming the session; `ADR-0029` §4 adds a 426
  that halts sync and blames neither. Both are prepared and in this
  milestone (`F043`, `F044`), and both add outcomes next to this one. Three
  unrelated refusals, and the generic name is already taken by the
  narrowest of them.

# Goal

Make a rejected session token a single state transition, raised once at the
API boundary and published through the authentication state that already
exists, so that every authenticated call — present and future — ends with
the app on the sign-in gate and the local data intact, and no screen has to
remember to check.

# Acceptance Criteria

- A 401 on any authenticated endpoint clears the session through
  `signOutAfterRevocation` without the calling screen taking part.
  Endpoints in scope: `/devices` (list, revoke), `/account/keys` (list,
  mint, revoke), `/account/keys` key material (read, write), and every
  `/sync` call.
- The boundary's only effect is that state transition: it clears the
  session and nothing else. No screen gains a revocation code path, and no
  new state is introduced beside `AuthService.session`.
- Local notes and the keyring survive it; only the session is cleared.
- `isUnauthorized` is read in exactly one place in `lib/`.
- The sync scheduler from `T002` stops because the session went null, not
  because it recognised a 401, and does not log the revocation as an
  unexpected failure.
- A bad API key at enrolment keeps its current login-screen message and
  clears nothing. The distinction is drawn on something more precise than
  the status code alone.
- A token that is absent locally is not a rejection. `SyncApiClient`'s
  "no token" case stops presenting itself as a 401, and a flush that meets
  it is skipped rather than signed out or logged as a defect.
- The session-rejection outcome names the session. `ADR-0028`'s per-row
  permanent rejection and `ADR-0029`'s 426 arrive in this same classifier
  under `F043` and `F044`, and must find the generic word free.
- Revoking the current device from the devices screen signs the device out
  rather than rendering a request-failed message, and does not wait for the
  next flush tick to do it.
- Tests drive at least one non-sync authenticated endpoint returning 401
  and assert the session is cleared and the keyring is not; the sync path
  keeps the coverage it has.
- The Auth section of `frontend/doc/architecture.md:442-463` says where
  this is enforced. Its present claim — "**A rejected token drops the app
  back to the gate — from the sync flush only**" — is accurate about the
  defect and names this task; it must be replaced by a description of the
  boundary, not merely edited.

# Decisions

Settled with the user on 2026-08-09 and 2026-08-10. Each was checked
against `doc/adr/`; none contradicts a recorded decision, and no ADR
changes.

- **Where the hook lives: `auth/` becomes a module and owns it.** A new
  `AuthModule` (`doc/adr/0022-features-are-modules.md`, binding on new
  work) follows `AuthService.session`, owns the authenticated `ApiClient`
  and the `AccountApiClient` built over it for the current session, and
  exposes the one method that installs the hook. `SyncModule` takes that
  method as its client factory, which is what makes "raised once" literal:
  a single expression in `lib/` turns a refused token into
  `signOutAfterRevocation`. `DevicesScreen` and `RecoveryKitBanner` stop
  building clients of their own and read the module's, which also ends
  `DevicesScreen` capturing `session.token` at construction.
- **The enrolment path is excluded by construction, twice over.** The hook
  fires only for a 401 on a request that actually carried a bearer token,
  and the client `AuthService` uses for `/auth/enrol` carries none and is
  built without a hook. No exemption list, and nothing to keep in step.
- **The gate does not explain itself here.** Landing on the login screen
  with no message is a silent state change, but saying "this device was
  signed out" is `F001`'s UX work and what becomes of unsynced edits after
  re-login is `F012`. Out of scope, deliberately.
- **What the boundary throws.** The ADRs were checked and are silent on how
  the client types a refused token — `ADR-0003` states the obligation, not
  its representation — so this is a code-level call. `ApiClient` throws
  `SessionRejected`, an `ApiException`, so downstream recognises the fact
  by type instead of re-deriving it from a status code. That is what lets
  `_classify` stop reading `isUnauthorized` without losing the quiet
  handling a revocation needs, and what keeps a local "no token" from
  wearing a 401's clothes.
- **`SyncRejected` becomes `SyncSessionRejected`.** Not cosmetic: `F043`
  and `F044` are both `ready` in this milestone and both add outcomes to
  this classifier for refusals that have nothing to do with the token.
  Renaming costs five call sites now and leaves each of the three able to
  say which refusal it is. Neither task's prompt or plan references the old
  name, so neither is invalidated.

# Evidence

- `frontend/lib/sync/domain/sync_scheduler.dart:178-184` — the only
  `isUnauthorized` read, and the classifier `F043` and `F044` extend next
- `frontend/lib/sync/sync_module.dart:184-193` — the reaction, under a
  comment naming this task as what deletes it
- `frontend/lib/sync/data/sync_api_client.dart:66-74` — a local condition
  wearing a 401
- `frontend/lib/core/network/api_client.dart:17-19, 72-110` — the choke
  point and the flag
- `frontend/lib/auth/presentation/devices_screen.dart:53-71, 109-167`
- `frontend/lib/auth/presentation/recovery_kit_banner.dart:54-88`
- `frontend/lib/auth/domain/auth_service.dart:57-64` — the reactive
  authentication state this integrates with, already there
- `frontend/lib/auth/domain/auth_service.dart:170-183` — what revocation
  must keep
- `backend/.../config/SecurityConfig.kt:41-43` and
  `backend/.../config/ApiExceptionHandler.kt:19-21` — the two 401s
- `backend/.../device/DeviceController.kt:40-49` — revoking self succeeds
- `doc/adr/0003-opaque-per-device-tokens.md:32-41` — the client-wide
  obligation this implements; no ADR changes
- `doc/adr/0022-features-are-modules.md` — the shape `AuthModule` takes
- `doc/adr/0028-outbox-gate.md:54-60` and
  `doc/adr/0029-api-version-negotiation.md:42-46` — the two other refusals
  heading for this classifier, built by `F043` and `F044` (both `ready`)
- `frontend/doc/architecture.md:456-463` — the claim that is not yet true
- `doc/recovery.md:113-116` — the promise about local data
