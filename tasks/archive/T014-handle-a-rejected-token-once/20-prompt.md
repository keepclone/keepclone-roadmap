# Execution Prompt

Read `10-description.md` first, and its **Decisions** section in
particular: every design fork on this task was put to the user and answered
on 2026-08-09 and 2026-08-10. Do not reopen one. `30-plan.md` has the
concrete shapes.

Turn "the server rejected this session's token" into one state transition,
raised at the API boundary and published through `AuthService.session`.

1. **`frontend/lib/core/network/api_client.dart`** — the boundary.
   `ApiClient` gains an optional `onSessionRejected` callback. In
   `_sendRaw`, a response the client already treats as an error becomes a
   `SessionRejected` (a new `ApiException` subclass) **only when the
   request carried a bearer token and the status is 401**; the callback
   fires and the exception is thrown. This is the one `isUnauthorized`
   read left in `lib/`.

2. **`frontend/lib/auth/auth_module.dart`** — new, `AuthModule implements
   Module` (`doc/adr/0022-features-are-modules.md`). It takes the
   `AuthService` and an injectable client factory, follows
   `AuthService.session`, and owns the authenticated `ApiClient` plus the
   `AccountApiClient` over it for the current session — closing the
   previous client when the session changes and on dispose.
   `authenticatedClient(Uri)` is the single place the hook is installed;
   `accountApi` is what screens read. `providers` publishes `AuthService`
   (moved off `app.dart`) and the module.

3. **`frontend/lib/sync/sync_module.dart`** — `createApiClient` becomes
   **required**, so no caller can build an unhooked authenticated client
   by omission. `onSessionRejected`, the `outcomes` subscription and
   `_onOutcome` all go: the branch its own comment promised this task
   would delete.

4. **`frontend/lib/sync/data/sync_api_client.dart`** — `_requireToken`
   stops fabricating a 401. It throws `MissingToken`, which is not an
   `ApiException`: nothing was refused, the session went null mid-flush.

5. **`frontend/lib/sync/domain/sync_outcome.dart` and
   `sync_scheduler.dart`** — rename `SyncRejected` to
   `SyncSessionRejected` and say in its doc comment what it is *not*
   (`ADR-0028`'s per-row permanent rejection, `ADR-0029`'s 426), because
   `F043` and `F044` add both to this classifier. `_classify` branches on
   type only: `MissingToken` → `SyncSkipped(suspended)`, `SessionRejected`
   → `SyncSessionRejected`, null status → `SyncUnreachable`, else
   `SyncFailed`. Do **not** build F043's permanent axis here.

6. **`frontend/lib/app.dart`** — construct `AuthModule` before
   `SyncModule` and pass `authenticatedClient` as the sync client factory,
   spread both modules' providers, dispose both. Drop the local
   `Provider<AuthService>.value`.

7. **`devices_screen.dart`, `recovery_kit_banner.dart`** — stop
   constructing `ApiClient`/`AccountApiClient`; read
   `AuthModule.accountApi`. A null one means the session has just gone and
   the gate is already replacing the screen, so there is nothing to do —
   say that in a comment, do not surface it. `account_screen.dart` follows
   the outcome rename.

Tests: a new `test/auth/auth_module_test.dart` drives a **non-sync**
authenticated endpoint returning 401 and asserts the session is cleared and
the keyring is not; that a 401 at enrolment clears nothing; and that the
account client follows the session and its predecessor is closed. Update
`test/sync/sync_module_test.dart`, `test/sync/sync_scheduler_test.dart` and
`test/support/test_harness.dart` for the changed constructors. Keep the
sync path's existing coverage.

Docs: rewrite the Auth section paragraph in `frontend/doc/architecture.md`
(`:456-463`) that currently describes the defect and names this task. No
ADR changes — the ADRs were checked and are silent on how the client types
a refused token.

Run `fvm flutter analyze` (must be clean) and `fvm flutter test`, and
report failures with their output.
