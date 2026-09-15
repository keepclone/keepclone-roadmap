# Result — F092: serve the web build from the backend

## Commit

```text
feat(backend): serve the app from the server that holds the notes

A self-hosted install is one URL now. The image builds the client with
the SDK the repository pins and the server hands it out at its root, so
the API is same-origin and no CORS policy has to exist. One list of
paths gets a page load past both rails -- the version floor, which a
browser declares nothing for, and the security chain -- and nothing
rewrites a path the build does not carry.

The two cross-origin isolation headers come with it, which is what moves
the client's database from IndexedDB to the origin private file system:
the storage ADR-0037 r3 names and the first web build could not reach.
On the web the enrolment screen now offers the origin the page came
from, instead of an emulator alias no browser can use.

Closes F092
```

## Summary

The backend serves the Flutter web build at `/`. The build context moved
up to the repository root so the image can see both halves; a Flutter
stage builds the client with the version `frontend/.fvmrc` pins and the
runtime stage takes `build/web` into `/app/web`, which is where
`spring.web.resources.static-locations` points.

Two rails stood between a browser and a file: the API version floor,
which a page load declares nothing for, and `anyRequest().authenticated()`.
Both now read one list, `WebClientPaths` in the server slice — a positive
list, so a file it does not name is a 401 and the app does not start,
which is the failure mode that is visible rather than silent.

The reviewer's shortest path in: `backend/doc/architecture/web-client.md`
says what is served, how it gets through, why the cache headers are what
they are, and what the isolation pair buys.

## Changes

| File | What it now does |
|---|---|
| `backend/Dockerfile` | three stages: the client, built with the SDK `.fvmrc` names; the jar; the runtime image carrying both. Every `COPY` is rooted at the repository |
| `backend/docker-compose.yml` | builds with `context: ..` and `dockerfile: backend/Dockerfile` |
| `.dockerignore` (new) | what `backend/.dockerignore` said, re-rooted, plus the client's outputs — `frontend/build` and `frontend/.dart_tool` are gigabytes in a working checkout |
| `backend/.dockerignore` | deleted; nothing reads it from the new context |
| `…/server/WebClientPaths.kt` (new) | the one list of what a browser may fetch anonymously, as matcher patterns and as a prefix test |
| `…/server/ApiVersionFilter.kt` | exempts that surface from the version floor, and says why a page load declares nothing |
| `…/config/SecurityConfig.kt` | permits that surface for GET and HEAD, and sets `Cross-Origin-Opener-Policy: same-origin` and `Cross-Origin-Embedder-Policy: require-corp` |
| `backend/src/main/resources/application.yml` | static locations at `file:/app/web/`, `no-cache` and `use-last-modified` |
| `…/server/WebClientApiTest.kt` (new) | the served surface over HTTP: the root answers, a file answers, the headers are what they must be, an unknown path is not the app, the floor and the token rule are untouched |
| `backend/src/test/resources/test-web-client/` (new) | two files standing in for a build, so the test is about the rails and not about Flutter |
| `backend/tool/smoke_test.py` | section 12: the app is served, CanvasKit is local, the cache and isolation headers are on the wire, an unknown path is not the app |
| `frontend/lib/auth/presentation/default_server_url_{native,web}.dart` (new) | the address the enrolment screen starts at: the page's own origin in a browser, the emulator alias everywhere else |
| `frontend/lib/auth/presentation/login_screen.dart` | takes that address as a parameter, so a widget test states it |
| `frontend/test/auth/login_screen_test.dart` | the screen offers the address it was handed |

Documentation is in its own section below.

## Tests

| Check | Baseline | After |
|---|---|---|
| `cd backend && ./gradlew test` | 179 passed | **186 passed**, 0 failures |
| `cd frontend && fvm flutter analyze` | clean | clean |
| `cd frontend && fvm flutter test` | 2636 passed | **2637 passed** |
| `cd frontend && fvm flutter build web --no-web-resources-cdn` | — | built; `"useLocalCanvasKit":true` present |
| `cairn arch check` / `cairn adr check` / `roady task check` | no findings | no findings |
| `python3 tool/smoke_test.py --base-url http://localhost:8091` | 100/100 | **107/107** |

By hand against a stack of this branch (`BACKEND_PORT=8091 docker compose
-p keepclone-mine up --build -d`, taken down with `-v`):

```text
GET /                200, Cache-Control: no-cache, Last-Modified,
                     COOP same-origin, COEP require-corp
GET /main.dart.js    304 when revalidated with If-Modified-Since
GET /canvaskit/canvaskit.wasm, /sqlite3.wasm, /drift_worker.js   200
GET /artefacts.lock  426 — a file the list does not name is not served
GET /no-such-path    426 — refused, never answered with index.html
grep @CrossOrigin / CorsConfigurationSource / addCorsMappings  nothing
```

In a browser against that stack: the app loads, the server field is
already `http://localhost:8091`, the server answers "this server can
create new accounts", an account is created, and a note typed in the
editor reaches the server — one snapshot, 703 bytes of ciphertext, read
back out of Postgres.

**Which storage the served origin gets: the origin private file system.**
On two fresh browser profiles, OPFS holds `drift_db`, a 312 KiB SQLite
file, while IndexedDB holds only drift's own `drift_mock_db` probe. That
is r3's storage, and the first web build's `sharedIndexedDb` finding is
answered: the headers were the whole distance.

**`crossOriginIsolated` was not read from the page itself** — see the
log. The header pair is read off the wire instead, and Chromium opening
OPFS at all is that isolation observed from the other side. A picture
added from the file picker under COEP was not exercised.

**`doc/security.md` needed nothing.** "Serve modified client code (web) —
fatal" is already its row for a host that serves the code, and this
change puts the code on the host that already holds the ciphertext, which
is ADR-0037 r4's own argument rather than a new exposure.

## Documentation

Updated in the same pass:

- `backend/doc/architecture/web-client.md` (new) — the page this change
  needed, carrying two traps: a file the list does not name is a 401, and
  Spring Security writes its own `Cache-Control` only where a response
  has none
- `backend/doc/architecture.md` — the index row for it
- `backend/doc/slices/server/{meta.yml,server.md}` and
  `backend/doc/slices/config/meta.yml`, `backend/doc/slices/README.md` —
  the slice grew a subject and `config → server` grew a port
- `backend/README.md` — the app is at `/`, and what `--build` now builds
- `frontend/README.md` — the backend serves this build; the build line
  needs the CDN flag; the dev server is still a second origin
- `frontend/doc/architecture/persistence.md` — a served origin lands on
  OPFS, and a dev server is the `sharedIndexedDb` case
- `doc/toolbox.md` — the build row gains the flag and its reason, the
  compose row says it builds the client too, the `run -d chrome` row is
  no longer waiting on this task, and a new row covers the browser
  against a stack that serves the app
- `doc/adr/0037-web-is-a-supported-target.md` — `built_note` and a dated
  Revisions entry

Deliberately left alone: `doc/security.md` (above), ADR-0037's
`rationale` and frontmatter above `built_note`, the design note, and
`frontend/web/sqlite3.wasm` and `frontend/web/drift_worker.js`.

## Follow-up

- **ADR-0037's `binds` does not name the backend paths that now serve the
  build**, so `cairn adr for backend/…/config/SecurityConfig.kt` will not
  offer it. Frontmatter above `built_note` is the maintainer's to edit.
- **COEP against the file picker is unexercised.** Adding a picture from
  the gallery on the served origin is the one path in the plan's risk
  list that no check here reached.
- **A browser check has no tab-scoped tooling in this workflow.** The
  toolbox row written for it says what to look at; what is missing is a
  way for an agent to look without driving the desktop's own windows.
