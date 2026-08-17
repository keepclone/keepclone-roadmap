# Execution Log

## 2026-08-12 — agent — context read, two design forks put to the user

Read `10-description.md`, `20-prompt.md`, `30-plan.md`,
`doc/adr/0029-api-version-negotiation.md` and the code both plans name.

**What F043 already left in place.** The classifier half of ADR-0029 §4
exists: `SyncFailure.updateRequired`, `upgradeRequiredStatus = 426`,
`SyncUpdateRequired` and its sentence on `AccountScreen`. So the failure
*fact* is already stated; what is missing is the header that provokes it,
the floor that enforces it, the `/server/info` preflight, and the app
actually stopping and saying so.

**Two questions the task flagged as unsettled** (`ai_confidence_reason`),
put to the user and answered:

1. *How far does "halts server operations" reach?* — **Sync only.** A 426
   becomes a fifth scheduler precondition, so the loop stops instead of
   re-provoking a 426 every five seconds; user-initiated calls on other
   screens keep surfacing their own message. Rejected: an app-wide gate
   through `ApiClient` mirroring `onSessionRejected`, which would thread a
   new dependency through `AuthModule`, `AuthService` and `SyncModule` to
   cover calls that are already attended by a screen showing the error.
2. *Where does the in-app prompt appear?* — **A `MaterialBanner` in the
   notes list**, mirroring `RecoveryKitBanner`. Rejected: a one-time dialog
   (interrupts, and there is nothing to decide in it) and account-screen-only
   (a user who never opens it just sees sync stop).

## 2026-08-12 — agent — decisions taken while implementing

**The 426 body needs a DTO, not a map.** `ApiExceptionHandler` returns
`mapOf("error" to ...)`, and Jackson's `SNAKE_CASE` strategy renames *bean
properties*, never map keys — so `minApiVersion` in a map would have gone
out camelCase and broken the wire convention silently. The 426 body is a
data class (`ApiVersionErrorResponse`), which is also what
`backend/CLAUDE.md` asks for.

**The filter routes through `HandlerExceptionResolver`.** The version check
has to run *before* authentication so a below-floor client gets 426 rather
than 401, which puts it in the servlet chain — outside
`@RestControllerAdvice`'s reach. Resolving the exception through the
injected `HandlerExceptionResolver` puts it back inside, so the error shape
stays defined in exactly one place.

**Exempt: `/server/info` and `/actuator/health`.** The first by design
(ADR-0029 §3 — the endpoint that carries the explanation must stay
reachable by the client that needs it). The second because a liveness probe
is an operator's, not a client's: 426ing Docker's healthcheck would take a
correctly-running server out of rotation over a client contract.

**Every existing backend test omits the header**, so `ApiTestClient` had to
send it by default or the whole suite would have 426ed. It now declares the
version the way the real client does, with the version as a constructor
parameter so the floor tests can send an old one or none.

**`ServerInfoDto`'s two new fields default to 1.** A server built before
this task omits them, and `api_version: 1` is exactly what such a server
speaks — so the default is the truth rather than a fallback. Required
fields would have made an older server parse as "not a keepclone server",
which is the failure mode `/server/info` exists to prevent.

## 2026-08-12 — agent — validated

- `./gradlew test` — **106 tests, 0 failures** (12 new; the whole suite had
  to be re-run against `ApiTestClient` now declaring the header, since
  without that change every existing test would have 426ed).
- `fvm flutter analyze` — clean. `fvm flutter test` — **446 passed**, up
  from 426, no skips: the stack was up, so the 8 cross-boundary tests ran
  rather than skipping themselves.
- Live stack (`docker compose up --build -d`) — `smoke_test.py` **60/60**,
  including the three new version checks. The live 426 body came back
  `{"api_version": 1, "min_api_version": 1, "error": "api_version_too_old"}`,
  which is the snake_case check the DTO decision above exists for.
- The 8 cross-boundary tests passing against the real backend is the
  header's real proof: the filter is on and every one of those calls went
  through it.

The stack was brought down afterwards, since this session started it.

Next: `50-result.md`, then `status: review`.
