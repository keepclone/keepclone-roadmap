# Execution Prompt

Read `10-description.md` and `doc/adr/0029-api-version-negotiation.md`
first; this prompt assumes both.

Backend:
1. Constants `API_VERSION = 1`; configurable floor
   (`server.api.min-version`, default 1) beside the existing
   registration property.
2. A filter/interceptor reads `Keepclone-Api-Version` on every request
   (including `/server/info` is harmless but exempt it so the too-old
   message itself stays reachable); below floor or missing → 426 through
   `ApiExceptionHandler`, body naming floor and current.
3. `ServerInfoResponse` gains `apiVersion`, `minApiVersion`.

Frontend:
4. `ApiClient` sends `Keepclone-Api-Version: 1` on every request; surface
   426 as its own failure type (`ApiException.isUpgradeRequired` or
   similar — one concept, one name).
5. Login screen: compare floors from `ServerInfoDto` before enrolment;
   below floor renders the too-old message instead of the form.
6. Sync path: the scheduler maps 426 to an update-required outcome (wire
   through F043's classifier if it has landed; otherwise extend
   `_classify` directly — F043 will absorb it). Sync stops; editing
   stays local-first; the queue drains after upgrade.

Tests both sides: floor below/at/missing; header present on every call
(walk the client's request builders); both UX paths. Run
`fvm flutter analyze`, `fvm flutter test`, and the backend suite.
