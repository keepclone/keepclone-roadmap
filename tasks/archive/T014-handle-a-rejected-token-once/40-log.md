# Execution Log

## 2026-08-10 — agent — preparation, then execution started

Task was `backlog` with no `20-prompt.md` or `30-plan.md`, so it was
prepared in the same pass. Dependency `T002` is `done`.

Read `00-meta.yml`, `10-description.md`, `schema.yml`, `instructions.md`,
`doc/adr/README.md`, ADRs 0003, 0008, 0021, 0022, 0028, 0029, and the code:
`api_client.dart`, `app.dart`, `auth_service.dart`, `auth_api_client.dart`,
`devices_screen.dart`, `recovery_kit_banner.dart`, `account_screen.dart`,
`sync_module.dart`, `sync_scheduler.dart`, `sync_outcome.dart`,
`sync_api_client.dart`, `main.dart`, `test/support/test_harness.dart`,
`test/app_test.dart`, `test/sync/sync_module_test.dart`.

**The description was stale in its central claim.** It said
`_SignedInApp._flush` is the only `isUnauthorized` read
(`app.dart:169-180`). `T002` moved that: the read is now
`SyncScheduler._classify` and the reaction is `SyncModule._onOutcome`,
whose comment already names this task as what deletes it. Description
corrected; nothing about the Goal changed.

Three open questions were put to the user and answered:

- **Where the hook lives** → `auth/` becomes a module
  (`doc/adr/0022-features-are-modules.md`) and owns the authenticated
  clients. Rejected: a bare callback at each construction site (moves the
  "remember to wire it" hazard one layer down) and a decorator (needs an
  interface extracted, removes no construction site).
- **The enrolment path** → excluded by construction, not by exemption.
- **What the boundary throws** → the user asked whether the ADRs settle
  it. They do not: `ADR-0003` states the client-wide obligation and no ADR
  says how the client types a refused token. Agent's call, recorded in the
  description: a `SessionRejected` subclass.

**The user's second answer earned the task its most useful finding.** They
pushed back on narrowing `SyncRejected` because a record can be rejected
permanently for reasons unrelated to auth — the size cap — and asked
whether tasks exist to build `ADR-0028`. They do: `F043` (outbox gate and
permanent rejections) and `F044` (API version negotiation), both `ready`,
both in `v1`, and both adding outcomes to `SyncScheduler._classify`.
Neither references `SyncRejected`, so nothing today breaks — but the
generic name is held by the narrowest of the three meanings. Renaming it
to `SyncSessionRejected` was added to this task's scope; `F043` and `F044`
are untouched.

Checked the same question in the other direction and found the mirror
defect: `SyncApiClient._requireToken` fabricates a local
`ApiException(statusCode: 401, error: "no_token")`, which `_classify`
today reads as a rejection and signs the device out over the client's own
state. Removing the status-code test removes the case; it becomes
`MissingToken` and classifies as skipped.

Status moved `backlog → in-progress` (through `ready`, which the prepared
prompt and plan satisfy).

Next: implement bottom-up per `30-plan.md` — boundary, module, callers,
sync classifier, composition root.

## 2026-08-10 — agent — implementation and validation

Implemented in plan order. The plan held, with two things it did not
foresee and one shape it named badly:

- **A stale reply could sign out the wrong session.** Firing the hook from
  the boundary bypasses `SyncScheduler._publish`, which until now was the
  only thing stopping a 401 from an abandoned session clearing the current
  one. The hook therefore carries the *token that was refused*, and
  `AuthModule._onTokenRejected` compares it against the one in hand. The
  guard ended up more precise than the one it replaces: it compares
  tokens, where the scheduler compared stack identity and knew nothing
  about auth. `_publish`'s doc comment was corrected to say what it no
  longer guards.
- **`DevicesScreen._load` needed the same catch as `_guard`.** Revoking
  this device is the ordinary way to reach a 401 here: the revoke returns
  204 and the reload that follows it is rejected. Without the catch the
  screen renders `invalid_token` across itself — reporting the promise
  being kept as a failure, which is the very symptom this task started
  from.
- The formatter mangled `AuthModule`'s function-typed constructor default,
  so it became the `AuthenticatedApiClientFactory` typedef.

`http_sync_transport_test.dart` was the only pre-existing test whose
*behaviour* changed: "refuses to call the server without a token" asserted
`ApiException`, which is exactly the conflation this task removes. It now
asserts `MissingToken`, and the rejected-push case asserts
`SessionRejected` rather than reading `isUnauthorized`.

Verified `isUnauthorized` has exactly one read in `lib/`
(`api_client.dart:146`); every other `401` there is the getter's own
definition or a comment.

`fvm flutter analyze` clean. `fvm flutter test`: 283 passed, 8 skipped —
the integration suite, which self-skips with no backend at
`localhost:8080`. Four files the formatter reports as unformatted
(`device_name_repository_test`, `editor_session_test`,
`recovery_kit_flag_test`, `sync_codec_test`) were already so before this
work and were left alone.

Status moved `in-progress → review`.
