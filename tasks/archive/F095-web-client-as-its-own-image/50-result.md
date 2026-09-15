# Result — F095: ship the web client as its own image beside the backend

# Commit

```text
feat(frontend): give the app an image of its own, beside the server

The backend served the web build at its root, so its build context was the
repository root, its image compiled a Flutter SDK, and `WebClientPaths`
threaded a browser's file list through the security chain and the version
filter. A backend-only developer paid for all of it.

Now there are two images in one compose stack at the root: nginx serving
the build on :9090, and the server on :8080 knowing nothing of it. Each
learns the other from one variable -- the app reads the API's address from
a config.json its image writes at start-up, the server allows exactly one
browser origin and no wildcard. The isolation and cache headers moved with
the files, to nginx. ApiClient joins its paths onto the server URL's base
path instead of resolving against it, so a deployment behind one domain
with a prefix works as well as two subdomains.

Closes F095
```

# Summary

The deployment is now two images and one compose file at the repository
root. What a reviewer should look at, in order:

1. **`config/SecurityConfig.kt`** — the chain lost the permit rules and the
   isolation headers and gained a CORS policy reading one origin from
   `keepclone.web.url` (`config/WebOriginProperties.kt`). The preflight is
   answered ahead of the version filter and the token filter, which is
   what makes it work at all: an `OPTIONS` carries neither header.
2. **`frontend/Dockerfile` + `nginx.conf` + `render-config-json.sh`** — the
   Flutter stage that was in `backend/Dockerfile`, an nginx runtime that
   sets COOP, COEP and `no-cache`, and the start-up script that renders
   `config.json` from `KEEPCLONE_BACKEND_URL`.
3. **`docker-compose.yml`** at the root — both ports from variables, both
   URL variables defaulting from those ports.
4. **`api_client.dart`'s `_addressOf`** — one line, and the reason a
   prefixed server URL survives.
5. **`doc/architecture/deployment.md`** — the serving story, once, at the
   root, where `backend/doc/architecture/web-client.md` used to be half of
   it.

# Changes

## The backend stops knowing about a client

| File | What it now does |
|---|---|
| `backend/Dockerfile` | Builds from `backend/` again; two stages, no Flutter, no `COPY --from=web` |
| `backend/.dockerignore` | Restored, rooted at `backend/` |
| `.dockerignore` (root) | Deleted — no context is rooted there any more |
| `…/server/WebClientPaths.kt` | Deleted |
| `…/server/WebClientApiTest.kt`, `test/resources/test-web-client/` | Deleted |
| `…/server/ApiVersionFilter.kt` | Two exemptions, not three; the `WebClientPaths` paragraph is gone |
| `…/config/SecurityConfig.kt` | No permit rules for a client, no COOP/COEP; `.cors` takes a source naming one origin, with the methods and headers the client sends, no credentials, 30-minute preflight cache |
| `…/config/WebOriginProperties.kt` (new) | `keepclone.web.url`, nullable — unset means no cross-origin browser is allowed, which is the one-domain deployment |
| `…/config/CorsApiTest.kt` (new) | A preflight from the configured origin is answered and names it; one from another origin is 403 with no allow-origin |
| `backend/src/main/resources/application.yml` | `spring.web.resources` gone; `keepclone.web.url` documented the way the storage default is |

## The client gets an image

| File | What it now does |
|---|---|
| `frontend/Dockerfile` (new) | Flutter stage cloning the SDK `.fvmrc` pins, `flutter build web --no-web-resources-cdn`, nginx runtime |
| `frontend/.dockerignore` (new) | Build outputs, `.dart_tool`, `.fvm`, android, linux, test, test_live, tool, doc |
| `frontend/nginx.conf` (new) | COOP `same-origin`, COEP `require-corp`, `Cache-Control: no-cache`, all `always`; `try_files … =404` and no SPA fallback |
| `frontend/render-config-json.sh` (new) | Run by nginx's own entrypoint; writes `config.json` from `KEEPCLONE_BACKEND_URL`, always, even empty |

## One stack, at the root

| File | What it now does |
|---|---|
| `docker-compose.yml` (new) | `db`, `backend` (context `backend/`), `web` (context `frontend/`); `${BACKEND_PORT:-8080}` and `${WEB_PORT:-9090}`; both URL variables defaulting from those ports |
| `backend/docker-compose.yml` | Deleted |
| `.env.example` (moved from `backend/`) | Seven variables: the four it had, `WEB_PORT`, and the two URLs, with what to set them to off this machine |
| `.gitignore` / `backend/.gitignore` | The `.env` line moved up with the file it protects |

## The client learns its server, and keeps a prefix

| File | What it now does |
|---|---|
| `…/auth/presentation/default_server_url_native.dart` | `Future<String>`, still the emulator alias |
| `…/auth/presentation/default_server_url_web.dart` | Fetches `Uri.base.resolve('config.json')` over `package:http`; `backendUrlFromConfig` is the pure half; every failure is an empty string |
| `…/auth/presentation/login_screen.dart` | Takes `defaultServerUrl`; no longer chooses it, and no longer carries the conditional import |
| `lib/main.dart`, `lib/app.dart` | The conditional import moved to `main.dart`, which awaits the address before `runApp` and hands it through `App` |
| `…/core/network/api_client.dart` | `_addressOf` joins a path onto the base URL's path; `Uri.resolve` would have replaced it |
| `frontend/test/core/api_client_test.dart` | A prefixed server URL keeps its prefix, `snapshots:purge` included; a bare one is addressed exactly as before |
| `frontend/test/auth/default_server_url_web_test.dart` (new) | What a `config.json` body prefills, and the four bodies that prefill nothing |
| `frontend/test/auth/login_screen_test.dart` | Follows the parameter |

## The checks follow the ports

`backend/tool/smoke_test.py` takes `--web-url` (default
`http://localhost:9090`). Section 12 runs against it and gained two checks
— `sqlite3.wasm` is `application/wasm`, and `config.json` names a backend
URL. Section 13 is new: a preflight from the app's origin is answered and
names that origin rather than a wildcard, the headers the client sends are
allowed, and a preflight from another origin is refused with no
allow-origin header.

# Tests

```text
cd backend  && ./gradlew test                     BUILD SUCCESSFUL — 181 tests, 0 failures
cd backend  && ./gradlew test --tests '*Cors*'    BUILD SUCCESSFUL — 2 tests
cd frontend && fvm flutter analyze                No issues found
cd frontend && fvm flutter test                   All tests passed — 2642
cd frontend && fvm dart format --set-exit-if-changed lib test   clean
cd frontend && fvm flutter build web --no-web-resources-cdn     Built build/web
cairn arch check / cairn adr check / roady task check            no findings
```

Baseline at `2c66677`, before the first edit: all of the above green, and
2637 frontend tests.

By hand, against a stack of its own
(`WEB_PORT=9091 BACKEND_PORT=8091 docker compose -p keepclone-mine`),
torn down with `-v`:

```text
curl -sI :9091/            200, Cross-Origin-Opener-Policy: same-origin,
                           Cross-Origin-Embedder-Policy: require-corp,
                           Cache-Control: no-cache, Last-Modified present
curl -s  :9091/config.json {"backend_url": "http://localhost:8091"}
curl -sI :9091/sqlite3.wasm            Content-Type: application/wasm
curl -s  :9091/notes/some-note-id      404 -- no SPA fallback
curl -s  :8091/                        426 -- the API serves no client
preflight from :9091       200, Access-Control-Allow-Origin: http://localhost:9091
                           Allow-Methods: GET,POST,PUT,DELETE
                           Allow-Headers: authorization, content-type,
                                          keepclone-api-version
                           Access-Control-Max-Age: 1800
preflight from evil.example            403, no Access-Control-Allow-Origin
smoke_test.py --base-url :8091 --web-url :9091     113/113 checks passed
docker compose config                  four concrete values, no ${ left
```

**The browser leg was run, through the Claude Chrome extension** (tab
id, no operating-system input). Against the same stack, on `:9091`:

```text
the app loads and prefills its server field with http://localhost:8091,
  which it can only have read from config.json
crossOriginIsolated                    true
navigator.storage.getDirectory()       drift_db  -- the database is in OPFS
indexedDB.databases()                  []        -- and not in IndexedDB
create account -> write a note -> back to the list:
  OPTIONS /accounts, /auth/enrol, /account/key-material,
          /sync/records:fetch, /sync/pull, /sync/push   all 200
  POST    /sync/push                                    200
  the note is in the list
```

That is the seventh acceptance criterion met: a cross-origin `fetch`
survives COEP, and the storage that opened is the origin private file
system.

**One thing leaves the origin, and it is not the build.** A cold load
fetches `KFOmCnqEu92Fr1Me4GZLCzYlKw.woff2` from `fonts.gstatic.com` —
CanvasKit's font fallback, which `--no-web-resources-cdn` does not govern.
It predates this change (the flag has only ever covered CanvasKit itself),
and `doc/toolbox.md`'s browser row now says so instead of claiming nothing
leaves.**

# Documentation

Updated in this pass:

- `doc/architecture/deployment.md` (**new**, indexed in
  `doc/architecture.md`) — the two images, the two variables, which side
  sets which header, both proxy layouts, and a trap on the one thing that
  reads the wrong way round: `require-corp` governs subresources, not a
  CORS-mode `fetch`, so a refused API call is a CORS fault and not a COEP
  one.
- `backend/doc/architecture/web-client.md` — **deleted**. Its positive-list
  trap died with `WebClientPaths`, and its Spring-Security-`Cache-Control`
  trap lost its subject when the backend stopped serving static resources.
  Its index row in `backend/doc/architecture.md` went with it.
- `backend/doc/slices/server/{meta.yml,server.md}`, `config/{meta.yml,config.md}`,
  `slices/README.md` — the slice lost the web subject and the stand-in
  resources; the `config → server` port lost `WebClientPaths`; the config
  page gained the CORS policy and why it runs first.
- `doc/toolbox.md` — the compose rows are at the root and name both ports,
  the smoke-test row names `--web-url`, the `flutter run -d chrome` row no
  longer says CORS is disabled, and the browser row is about the web image
  with the `curl` checks beside it.
- `README.md`, `backend/README.md`, `frontend/README.md`, `CLAUDE.md`,
  `backend/CLAUDE.md`, `frontend/CLAUDE.md`,
  `backend/doc/architecture/testing.md`,
  `frontend/doc/architecture/persistence.md` — where the stack comes up,
  what is on which port, and who sends the isolation headers.
- `frontend/tool/golden_path_check.py`,
  `frontend/test_live/live_backend_sync_test.dart` — help text only; their
  defaults are the backend port and were already right.
- `doc/adr/0037-web-is-a-supported-target.md` — `built_note` lost its
  clause about the backend still serving the build, and `binds` dropped
  `backend/Dockerfile` and `WebClientPaths.kt` for `frontend/Dockerfile`,
  `docker-compose.yml`, `config/SecurityConfig.kt` and `api_client.dart`.
  No new revision, and nothing else touched.

Deliberately left alone:

- `doc/design-notes/2026-09-15-web-as-a-supported-target.md` — dated
  thinking, and it records what was thought then.
- `doc/security.md` — it never named the serving; its web row is about
  browser storage and is still true.
- `frontend/web/sqlite3.wasm`, `drift_worker.js`, `artefacts.lock`.

# Follow-up

- **The web image has no healthcheck.** Compose reports it healthy the
  moment nginx is up, which is true but says nothing about the files. The
  smoke test's `--web-url` covers it for a check run by hand; a
  `wget --spider /index.html` in the image would cover `up --wait`.
- **`KEEPCLONE_WEB_URL` allows exactly one origin.** A deployment reached
  by two names — `notes.example.com` and a LAN address — needs two, and
  `WebOriginProperties.url` is a single string. Nothing asked for it yet;
  the change is a list and a `why` in the record.
- **A cold load fetches Roboto from `fonts.gstatic.com`.** Measured here,
  pre-existing, and out of this task's scope: `--no-web-resources-cdn`
  covers CanvasKit and not CanvasKit's font fallback, so a self-hosted
  install with no route out renders with whatever font the browser has.
  Bundling the family, or accepting the fallback in writing, is a task
  nobody has filed.
- **F093** is what keeps ADR-0037 at `built: partial`.
