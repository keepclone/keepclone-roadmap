# Negotiate the API version: header, 426, and the /server/info floor

# Abstract

No mechanism exists to retire an incompatible client

# Context

ADR-0018 reserved "a versioned wire change" without building the
mechanism: nothing today lets a server refuse a client whose API contract
it no longer speaks, and nothing lets a client learn it is too old before
it fails strangely mid-sync. Self-hosted operators — the deployment model
— have no lever to retire a broken build.

ADR-0029 decides the mechanism, and separates the axes deliberately: this
is the client–server contract (endpoints, DTOs, row shape, cursor), an
integer starting at 1, bumped only on breaking change. The payload format
generation (ADR-0026) is the client–client axis, invisible to the server,
and never rides a header.

# Goal

Implement ADR-0029: every request carries `Keepclone-Api-Version`, the
server rejects below-floor requests with 426 in the standard error shape
naming floor and current, `/server/info` reports both numbers, and the
client treats below-floor as "stop server operations and prompt an app
update" — not as a sync failure and not blaming a queued row.

# Acceptance Criteria

- Every frontend request sends `Keepclone-Api-Version: 1`.
- The server rejects a request below its floor with **426**, body in the
  `ApiExceptionHandler` shape, naming `minApiVersion` and `apiVersion`;
  a missing header counts as below every floor.
- `/server/info` gains `apiVersion` and `minApiVersion`; the floor is
  operator-configurable, defaulting to 1.
- The login screen checks the floor before enrolment and says "this app
  is too old for this server" instead of failing on a later call.
- A 426 mid-session maps to a distinct sync outcome: sync stops, the
  user is prompted to update, local editing continues, no row is blamed
  (F043's classifier routes it).
- Anonymous access rules for `/server/info` are unchanged.
- Backend tests cover the floor (below, at, missing header); frontend
  tests cover the header on every client call and both UX paths.
- `fvm flutter analyze` clean, both test suites green.

# Evidence

- `doc/adr/0029-api-version-negotiation.md` — the decision, argued
  2026-08-09.
- `backend/.../server/ServerInfoController.kt` — the endpoint to extend.
- `backend/.../config/ApiExceptionHandler.kt` — the one error shape.
- `frontend/lib/auth/presentation/login_screen.dart:39` — already
  consumes `/server/info` pre-auth.
