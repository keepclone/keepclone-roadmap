# Analysis

Independent of the other three resiliency tasks — no shared files beyond
one classifier branch — so it can run at any point in the milestone.
Additive on both sides; no wire break (the first enforced floor is 1,
which every build carrying the header satisfies).

# Implementation Strategy

Backend floor first (it is inert until a client sends the header), then
the client header, then the two UX paths. Exempt `/server/info` from
enforcement so the explanation stays reachable by any client.

# Files to Modify

- backend: `server/ServerInfoController.kt`, `server/dto/ServerDtos.kt`,
  new version filter beside the security config, properties.
- frontend: `core` ApiClient (header + 426 surface),
  `auth/data/dto/auth_dtos.dart` (+ regenerate),
  `auth/presentation/login_screen.dart`,
  `sync/domain/sync_scheduler.dart` (426 outcome).
- Tests: backend controller/filter tests; frontend client, login, and
  scheduler tests.

# Task Checklist

- [ ] Server floor + 426 with named versions; `/server/info` exempt.
- [ ] `/server/info` reports `apiVersion` and `minApiVersion`.
- [ ] Header on every frontend request.
- [ ] Login preflight message below floor.
- [ ] 426 mid-session → update-required outcome, sync stops, no row
      blamed.
- [ ] Both suites green; `fvm flutter analyze` clean.

# Risks

- **Blocking the explanation.** Enforcing the floor on `/server/info`
  itself would lock out the client that most needs the message —
  exempted by design; test it.
- **Filter ordering** relative to Spring Security: the 426 must fire for
  authenticated and anonymous routes alike without weakening the 401
  rules T009 asserted; put it before auth and keep the security tests
  green.
