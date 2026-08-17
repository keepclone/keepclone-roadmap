# Result

## Commit

```text
feat(api): negotiate the API version and retire a client below the floor

Nothing let a server refuse a client whose contract it no longer speaks,
and nothing let a client learn it was too old before failing strangely
mid-sync. Every request now declares Keepclone-Api-Version; a server
answers 426 below its configurable floor, naming both numbers;
/server/info publishes them so the login screen can say so before a key
is typed; and a 426 mid-session stops the sync loop and raises a standing
prompt instead of blaming a queued row.

Implements ADR-0029.
```

## Summary

Additive on both sides and no wire break: the first enforced floor is 1,
which every build carrying the header satisfies.

**Server.** `ApiVersionFilter` sits before `DeviceTokenAuthFilter` — before
authentication, so a client too old to be served is told that rather than
handed a 401 for a token this server was never going to honour. Below
`keepclone.server.api.min-version` (default 1), or declaring nothing, gets
426 in the standard error shape plus the two numbers. `/server/info` and
`/actuator/health` are exempt: the first carries the explanation, the second
is the operator's probe and not a client's.

**Client.** `ApiClient` declares the version on every request. Below the
floor the login screen renders the explanation in place of the enrolment
form; mid-session a 426 cancels the timer and raises `updateRequired`, a
fifth scheduler precondition, so the refusal happens once per launch rather
than every five seconds. Local editing is untouched and the queue drains
after the upgrade.

Two questions the task flagged as open (`ai_confidence: 4`) were put to the
user and answered before any code: the halt covers sync's loop rather than
every call in the app, and the in-app prompt is a standing banner rather
than a dialog. Both are recorded in `40-log.md` and in ADR-0029's revision.

## Changes

**Backend**

- `server/ApiVersionProperties.kt` *(new)* — `API_VERSION = 1`, the header
  name, the configurable floor, `ApiVersionPolicy` (the `RegistrationPolicy`
  pattern: one narrow question, asked without reading another slice's
  configuration) and `ApiVersionTooOldException` carrying both numbers.
- `server/ApiVersionFilter.kt` *(new)* — reads the header, exempts the two
  paths, and resolves its failure through `HandlerExceptionResolver` so the
  error shape stays defined in one place.
- `server/dto/ServerDtos.kt` — `apiVersion`/`minApiVersion` on
  `ServerInfoResponse`; `ApiVersionErrorResponse` for the 426 body.
- `server/ServerInfoController.kt`, `config/ApiExceptionHandler.kt`,
  `config/SecurityConfig.kt` — publish, map, place.
- `src/main/resources/application.yml` — `keepclone.server.api.min-version`.
- `src/test/.../support/ApiTestClient.kt` — declares the version on every
  call, as the real client does, with it as a constructor parameter so the
  floor tests can send an old one or none.
- `tool/smoke_test.py` — the header on every request, `Api.as_version` for a
  client that declares something else, and a new section 11.

**Frontend**

- `core/network/api_version.dart` *(new)* — `apiVersion`,
  `apiVersionHeader`, `upgradeRequiredStatus`. The status constant moved
  here from `sync_failure.dart`, because `ApiException.isUpgradeRequired`
  and the sync classifier now read the same one.
- `core/network/api_client.dart` — the header on every request;
  `isUpgradeRequired`.
- `auth/data/dto/auth_dtos.dart` — the two fields on `ServerInfoDto`,
  defaulting to 1 (+ regenerate).
- `auth/presentation/login_screen.dart` — the preflight, the notice that
  replaces the form, and a 426 on enrolment mapped to the same message
  rather than to "bad key".
- `sync/domain/sync_scheduler.dart` — the fifth precondition:
  `SyncUpdateRequired` cancels the timer and sets `updateRequired`; a new
  activation clears it.
- `sync/domain/sync_outcome.dart` — `SyncSkipReason.updateRequired`.
- `sync/sync_module.dart` — `updateRequired` forwarded, not copied.
- `sync/presentation/update_required_banner.dart` *(new)* — the standing
  prompt. First `presentation/` file in `sync/`.
- `notes/presentation/notes_list/notes_list_screen.dart`,
  `auth/presentation/account_screen.dart` — the banner, and the sentence for
  the new skip reason.

## Tests

- **Backend** `./gradlew test` green, **106 tests, 0 failures** (was 94).
  `server/ApiVersionApiTest.kt` *(new, 12 cases in two classes)*: a missing
  header, a client at the floor, a client ahead of it, the refusal naming
  both numbers, `/server/info` and `/actuator/health` reachable without a
  header, and a missing token still 401ing rather than 426ing — that last
  one is what asserts the filter did not swallow the anonymous rules T009
  set. `RaisedApiFloorTest` runs the same server with the floor at 2: the
  advertised floor, a below-floor refusal, and an authenticated route
  refused before the token is read.
- **Frontend** `fvm flutter analyze` clean, `fvm flutter test` green, **446
  passed** (was 426, and with no skips because the stack was up).
  `test/core/api_client_test.dart` *(new, 4 cases)* walks every request
  builder for the header and separates a 426 from an ordinary refusal.
  `test/sync/update_required_banner_test.dart` *(new, 2 cases)* drives a
  real `SyncModule` from a 426 to the rendered banner, and asserts a 503
  raises nothing. `sync_scheduler_test` gained the loop stopping, a
  requested sync reporting the precondition, and re-enrolment clearing it;
  `login_screen_test` gained the too-old path, the still-supported path, and
  a server that names no floor.
- **Live stack** `docker compose up --build -d`, then `smoke_test.py`
  **60/60**, and the 8 cross-boundary tests in `frontend/test/integration`
  green against the real backend — which is the header's real proof, since
  every one of those calls went through the live filter.

Every pre-existing backend test had to keep passing through a filter none of
them knew about; `ApiTestClient` declaring the version is what made that
true, and is the honest fix rather than exempting more paths.

## Documentation

- `doc/adr/0029-api-version-negotiation.md` — status `Accepted, revised,
  built`; a revision recording the four things settled by building it: the
  two exempt paths (and that `/actuator/health` was not considered when the
  ADR was written), the property name, how far the halt reaches and why the
  app-wide alternative was rejected, and reading an absent field as version 1.
- `doc/adr/README.md` — the status.
- `doc/architecture.md` — enforcement, the exemptions, the operator's lever
  and what the client does; the "not built yet" bullet rewritten, since the
  handshake is built and only the *per-record* "needs a newer app" surface
  (F001, ADR-0026) is left.
- `backend/doc/architecture.md` — the filter and its placement, the 426
  body, the `server/` slice line, the endpoint table, and two new entries
  under "things that bit us": a filter is outside `@RestControllerAdvice`'s
  reach, and Jackson's `SNAKE_CASE` renames bean properties but not map keys.
- `frontend/doc/architecture.md` — the fifth precondition, the loop stopping,
  the banner, the login preflight, and `sync/presentation/` in the layout.

## Follow-up

- **`F001` still owns the per-record case.** This says "your app is too old"
  about the client as a whole. A single record held by the format ladder
  ([ADR-0026](../../adr/0026-payload-format-versioning.md)) still has no
  screen naming it.
- **A lowered floor needs a restart to be noticed.** If an operator raises
  the floor and then lowers it again, this build stays stopped until the app
  restarts or the device re-enrols. Deliberate — the answer normally changes
  only with a new build — but it is the one case where the halt outlives its
  cause.
- **Nothing exercises a bump.** The floor mechanism is tested; going from
  version 1 to 2 is not, because there is no second version yet. The first
  real breaking change is what proves the ladder, and both sides' constants
  are single-definition so that it is a two-line change.
