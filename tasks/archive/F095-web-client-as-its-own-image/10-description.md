# Ship the web client as its own image beside the backend

# Abstract

The backend builds and serves the client, so it knows a browser's files
and a backend developer builds a Flutter SDK

# Context

`F092` made the backend serve the web build at its root (ADR-0037 r4 as
it then read). Living with it, the maintainer reversed the call on
2026-09-15, and ADR-0037 r4 now says what replaces it. What was wrong:
`WebClientPaths` threads a client's file list through `SecurityConfig`
and `ApiVersionFilter`; the backend Dockerfile's context is the
repository root and its image builds a Flutter SDK, so
`cd backend && docker compose up --build` no longer works and a
backend-only developer pays for the client.

## Settled with the maintainer on 2026-09-15

- **Two images in one compose stack at the repository root.** `web`
  (nginx serving `build/web`, built by a Flutter stage in
  `frontend/Dockerfile` that clones the SDK at the version `.fvmrc`
  pins; the clone stays, Cirrus Labs no longer publishes images) and
  `backend` (context back to `backend/`, no client in it). Each context
  keeps its own `.dockerignore`; the root one goes.
- **Ports from variables** with defaults: web `${WEB_PORT:-9090}`,
  backend `${BACKEND_PORT:-8080}`, the way `BACKEND_PORT` already works.
- **Two URL variables**, defaulting from the ports, overridable from a
  root `.env`: `KEEPCLONE_BACKEND_URL` is written by the web image's
  entrypoint into a `config.json` served beside the app, which the web
  build reads once at startup to prefill the server field (still
  editable, the session keeps what was used, a missing file degrades to
  typing). `KEEPCLONE_WEB_URL` is the one origin the backend's CORS
  policy allows; no wildcard.
- **The backend knows nothing of the client.** `WebClientPaths`, its
  test, the permit rules, the version-filter exemption, the isolation
  headers and `spring.web.resources` go. A `cors` block in the security
  chain, reading the allowed origin from configuration, comes; one test
  drives a preflight over HTTP.
- **Isolation and cache headers move to nginx**: COOP `same-origin`,
  COEP `require-corp`, `no-cache` with last-modified, so the origin
  private file system stays and a redeploy reaches an open tab on
  reload. Under COEP a cross-origin API call needs the CORS headers the
  backend now sends; nothing else.
- **Both proxy layouts are supported.** Two subdomains: the two
  variables name them. One domain with a prefix, the proxy stripping
  it: same origin, so CORS never triggers, and the client must join its
  paths onto the server URL's base path. Today `ApiClient` resolves
  absolute paths (`/sync/push`) with `Uri.resolve`, which drops a base
  path, so `https://example.com/api` becomes `https://example.com/sync/push`.
  That is one line and one test, folded in here.
- **The CanvasKit flag stays** (`--no-web-resources-cdn`), for the
  reason F092 gave.
- **The smoke test's served-surface checks** move to the web port or go,
  as `task-prepare` judges; the API checks stay on the backend port.

## Settled in preparation

Nothing is open. The judgment the last bullet above delegates, and the
four forks the maintainer was not asked about, are taken in `30-plan.md`
with an `if_no` each: where the allowed origin is configured (A1), where
the serving story is documented once `web-client.md` goes (A2), what
becomes of the smoke test's served-surface checks (A3 — they move to the
web port behind a `--web-url`, and a CORS section joins them on the
backend port), and where the startup read of `config.json` lives (A4).

How the web image's entrypoint renders `config.json` — envsubst or a
shell heredoc — is the executor's.

# Goal

`docker compose up --build` from the repository root serves the app on
one port and the API on another; the app comes up already pointed at the
API; the backend contains no client concern; a deployment behind a proxy
works with two subdomains or one domain with a prefix.

# Acceptance Criteria

- `backend/Dockerfile` builds from `backend/` again and contains no
  Flutter; `cd backend && ./gradlew test` and the smoke test are
  unchanged in what they need.
- `frontend/Dockerfile` builds the client with the pinned SDK and serves
  it with nginx; its image sets COOP, COEP and cache headers, verified
  with curl.
- The root `docker-compose.yml` publishes both ports from variables and
  passes both URL variables with defaults derived from the ports;
  `backend/docker-compose.yml` is gone and every doc that named it says
  the root.
- The web image serves `config.json` rendered from `KEEPCLONE_BACKEND_URL`,
  and the web build prefills the server field from it; with the file
  missing the field is empty and the app still works.
- `SecurityConfig`, `ApiVersionFilter` and `application.yml` carry no
  client path; the security chain has a CORS policy allowing exactly
  `KEEPCLONE_WEB_URL`; a backend test proves a preflight from that
  origin is allowed and one from another origin is not.
- `ApiClient` keeps the server URL's base path: a unit test with a
  prefixed server URL sees the prefix in the request.
- The by-hand check: the app served on the web port enrols and writes
  a note against the API on the backend port, with the CORS headers
  visible in the browser's request log.
- `doc/toolbox.md`, `backend/README.md`, `frontend/README.md`,
  `backend/doc/architecture.md` (and `web-client.md`, removed or
  rewritten), the backend slice registry, `frontend/doc/architecture/persistence.md`,
  `doc/security.md` if it names the serving, and ADR-0037 (`binds`,
  `built_note`) are true in the same pass. The revision on ADR-0037 is
  already written.

# Evidence

- ADR-0037 r4 and its 2026-09-15 revision reversing F092
- `F092`'s 50-result.md, for what is being taken out
- `backend/src/main/kotlin/com/keepclone/backend/config/SecurityConfig.kt`,
  `server/ApiVersionFilter.kt`, `server/WebClientPaths.kt`
- `frontend/lib/core/network/api_client.dart:301` — `_baseUrl.resolve(path)`
  with absolute paths
- `frontend/lib/auth/presentation/default_server_url_web.dart` — the
  page-origin default that is wrong across two ports
