# Plan — F095: ship the web client as its own image beside the backend

# Analysis

What F092 built, verified against the tree at `2c66677`:

```yaml
backend/Dockerfile:
  context: the repository root; four stages, the first a Flutter SDK
    cloned at the version frontend/.fvmrc pins, building
    `flutter build web --no-web-resources-cdn` and copying build/web
    into /app/web
.dockerignore (root):
  the re-rooted backend patterns plus frontend/build and .dart_tool;
  backend/.dockerignore was deleted (its five lines are in
  `git show eacef72^:backend/.dockerignore`)
backend/docker-compose.yml:
  name: keepclone; db + backend; build.context: ..; one published port
  ${BACKEND_PORT:-8080}; .env.example beside it names four variables
server/WebClientPaths.kt:
  eleven file paths plus /assets/ /canvaskit/ /icons/, published twice —
  `patterns` (matchers) and `covers(path)` (prefix test)
config/SecurityConfig.kt:
  `.cors { it.disable() }`; COOP same-origin and COEP require-corp in the
  headers block; GET and HEAD permitted for WebClientPaths.patterns
server/ApiVersionFilter.kt:
  shouldNotFilter also true for WebClientPaths.covers(requestURI)
application.yml:
  spring.web.resources.static-locations: file:/app/web/, no-cache,
  use-last-modified
tests:
  server/WebClientApiTest.kt + test/resources/test-web-client/{index.html,
  flutter_bootstrap.js}
tool/smoke_test.py:
  check_web_client() — section 12, six checks, on --base-url
```

Client side:

- `frontend/lib/core/network/api_client.dart:301` —
  `http.Request(method, _baseUrl.resolve(path))`, and every call site passes
  an absolute path (`/server/info`, `/sync/push`, `/sync/snapshots:purge`,
  `/attachment/blobs/<hash>`; no path carries a query). `Uri.resolve` of an
  absolute path replaces the base's path, so a server URL with a prefix
  loses it.
- `frontend/lib/auth/presentation/default_server_url_{native,web}.dart` —
  a synchronous `String defaultServerUrlForThisBuild()`, chosen by a
  conditional import in `login_screen.dart:8`, which takes it as
  `readDefaultServerUrl`. The web half returns `web.window.location.origin`,
  which with two ports is the *web* port and therefore wrong.
- `frontend/lib/main.dart` is the only place that asks the platform
  anything (`platform_storage.dart`), and the `app` slice may already reach
  `frontend/lib/auth/presentation/**` (`frontend/doc/slices/app/meta.yml`),
  so a startup read needs no registry change.
- The client reads no response header, so CORS needs no `exposedHeaders`.

Docs naming the current shape (grep, excluding `frontend/build/`):
`README.md:40`, `CLAUDE.md:85`, `backend/CLAUDE.md:25`,
`frontend/CLAUDE.md:164`, `backend/README.md:11,16,26,82,111,125,135,151,157`,
`frontend/README.md:14,45-48,126,148,161`,
`doc/toolbox.md:117-145,181-205,246-265,300-360`,
`backend/doc/architecture.md:16`, `backend/doc/architecture/web-client.md`,
`backend/doc/architecture/testing.md:5`,
`backend/doc/slices/{server/meta.yml,server/server.md,config/meta.yml,README.md:45}`,
`frontend/doc/architecture/persistence.md:214-231`,
`frontend/tool/golden_path_check.py:29,64,596`,
`frontend/test_live/live_backend_sync_test.dart:10,391,393,857`,
`doc/adr/0037-…md` (`built_note`, `binds`).

`cairn arch check`, `cairn adr check` and `roady task check` are all clean
today, so every line of the gate below is about this change.

# Implementation Strategy

Two contexts, two images, one compose file at the root. The backend goes
back to what it was before F092 and gains one thing it did not have: a CORS
policy naming one origin. The client gains an image of its own, and learns
its server from a file that image writes.

```text
CD  what the deployment is after this

  docker-compose.yml (root, name: keepclone)
    ├── db       postgres:17-alpine
    ├── backend  context backend/ ── ${BACKEND_PORT:-8080}:8080
    │              KEEPCLONE_WEB_URL ─▶ the one CORS origin
    └── web      context frontend/ ─── ${WEB_PORT:-9090}:80
                   KEEPCLONE_BACKEND_URL ─▶ /config.json ─▶ server field
```

Shapes rejected on the way:

- **nginx proxying `/api` to the backend**, to keep one origin out of the
  box. That is a third layout nobody asked for, and it makes the image
  decide a deployment question the operator owns. The two layouts ADR-0037
  r4 names are the operator's to build with a proxy of their own.
- **Keeping the served-surface checks on the backend's port.** They are
  about files the backend no longer has.
- **A compile-time `--dart-define` for the backend URL.** It would put a
  deployment's address inside the image, so a self-hoster could not use the
  published one.
- **Resolving `config.json` from `window.location.origin`.** `Uri.base`
  carries the page's *path* too, so a client served under a prefix finds
  its config where the proxy actually put it.

## Assumptions

The maintainer settled every fork on 2026-09-15 and is not available for
these four. Each is decided here with an `if_no` so nothing waits on an
answer; none of them changes the Goal or the Acceptance Criteria.

```yaml
- id: A1
  fork: where the allowed origin is configured, and under what name
  taken: >-
    A @ConfigurationProperties in `config/` bound at prefix `keepclone.web`
    with one nullable `url`, which Spring's relaxed binding fills from
    KEEPCLONE_WEB_URL — the mechanism
    KEEPCLONE_ACCOUNT_STORAGE_DEFAULT_BYTES already uses. Unset means no
    cross-origin client is allowed, which is exactly the one-domain
    deployment where CORS never triggers; application.yml documents it the
    way `account.storage.default-bytes` is documented.
  why: >-
    Which origin this deployment allows is the security chain's own
    configuration, and `config/` owns that chain. Putting it in `server/`
    would give the backend a "web client" concept again, which is the
    coupling this task exists to remove — and it would keep a
    `config → server` port that otherwise goes away.
  if_no: >-
    Put the class in `server/` beside ApiVersionProperties; step 9 then
    keeps `WebClientPaths`' slot in `backend/doc/slices/config/meta.yml`
    with the new type instead of deleting the entry.
  decided: >-
    yes, as recommended, on 2026-09-15 by the session driving the task
    on the maintainer's instruction.

- id: A2
  fork: where the serving story is documented once web-client.md goes
  taken: >-
    A new `doc/architecture/deployment.md` at the repository root, indexed
    in `doc/architecture.md`: the two images, the two variables, which side
    sets the isolation and cache headers, and the two proxy layouts.
    `backend/doc/architecture/web-client.md` is deleted with both its
    traps — the positive-list trap dies with WebClientPaths, and the
    Spring-Security-Cache-Control trap loses its subject when the backend
    serves no static resources.
  why: >-
    The deployment now spans both images, and cross-cutting design lives at
    the root (root CLAUDE.md). A backend page describing an nginx image
    would be the same mistake in the other direction.
  if_no: >-
    Fold the same content into `frontend/README.md` and `backend/README.md`
    and drop the new page; the index row in `doc/architecture.md` then is
    not added.
  decided: >-
    yes, as recommended, on 2026-09-15 by the session driving the task
    on the maintainer's instruction.

- id: A3
  fork: what becomes of the smoke test's section 12
  taken: >-
    It stays, moved onto a new `--web-url` argument defaulting to
    http://localhost:9090 the way --base-url defaults to :8080, and gains a
    check that `/config.json` names a backend URL. A new section drives the
    CORS preflight against --base-url: allowed from KEEPCLONE_WEB_URL,
    refused from another origin.
  why: >-
    One compose stack brings both ports up, so the checks need nothing the
    smoke test did not already need (section 12 already failed against a
    stack built without a client). Deleting them would drop the only
    automated proof that the isolation and cache headers survived the move
    to nginx.
  if_no: >-
    Delete check_web_client() and cover the web image by curl only, in the
    by-hand check and its toolbox row; the CORS section stays either way.
  decided: >-
    yes, as recommended, on 2026-09-15 by the session driving the task
    on the maintainer's instruction.

- id: A4
  fork: where the startup read of config.json lives
  taken: >-
    The two `default_server_url_*.dart` halves stay in
    `auth/presentation/`, become `Future<String>`, and are chosen by a
    conditional import in `main.dart`, which awaits the value before
    `runApp` and hands it through `App` to `LoginScreen`. The web half
    fetches `Uri.base.resolve('config.json')` and returns an empty string
    when it is missing or unreadable; the native half keeps the emulator
    alias. The body-to-URL step is a pure function so a VM test can drive
    it — a file importing `package:web` cannot run under `fvm flutter
    test`.
  why: >-
    main.dart is already the only place allowed to ask the platform
    anything, and the `app` slice already declares
    `frontend/lib/auth/presentation/**`, so nothing in the registry moves.
  if_no: >-
    Move the two halves beside `main.dart` as an `export … if
    (dart.library.js_interop)` library in the shape of
    `platform_storage.dart`; `frontend/doc/slices/app/meta.yml` then owns
    them and the auth `via` list is untouched.
  decided: >-
    yes, as recommended, on 2026-09-15 by the session driving the task
    on the maintainer's instruction.
```

# Files to Modify

| File | Why it changes |
|---|---|
| `backend/Dockerfile` | context back to `backend/`, the Flutter stage and the `COPY --from=web` gone, every `COPY` re-rooted |
| `backend/.dockerignore` | restored (it is `git show eacef72^:backend/.dockerignore`) |
| `.dockerignore` | deleted — no context is rooted here any more |
| `backend/docker-compose.yml` | deleted |
| `docker-compose.yml` (new) | both images, both ports, both URL variables |
| `.env.example` (new, from `backend/.env.example`) | the two ports and the two URLs join the four it already names |
| `backend/.env.example` | deleted |
| `.gitignore` | gains the `.env` line `backend/.gitignore` carried |
| `backend/.gitignore` | loses it |
| `…/server/WebClientPaths.kt` | deleted |
| `…/server/WebClientApiTest.kt`, `test/resources/test-web-client/` | deleted |
| `…/config/SecurityConfig.kt` | the permit rules, the isolation headers and the `WebClientPaths` import go; `.cors {}` gains a source reading the one allowed origin |
| `…/config/` (new properties class) | the allowed origin, per A1 |
| `…/config/` (new test) | a preflight over HTTP from the allowed origin and from another |
| `…/server/ApiVersionFilter.kt` | the exemption and its KDoc paragraph go |
| `backend/src/main/resources/application.yml` | `spring.web.resources` goes; the new `keepclone.web.url` is documented |
| `frontend/Dockerfile` (new) | Flutter stage cloning the SDK `.fvmrc` pins, `--no-web-resources-cdn`, nginx runtime |
| `frontend/.dockerignore` (new) | build outputs, `.dart_tool`, `.fvm`, android, linux, test, test_live, tool, doc |
| `frontend/nginx.conf` + entrypoint (new) | COOP, COEP, `no-cache` with last-modified, and `config.json` rendered from `KEEPCLONE_BACKEND_URL` |
| `frontend/lib/core/network/api_client.dart` | join a path onto the base URL's path instead of replacing it |
| `frontend/test/core/api_client_test.dart` | the prefix claim |
| `frontend/lib/auth/presentation/default_server_url_{native,web}.dart` | async, and the web half reads `config.json` (A4) |
| `frontend/lib/auth/presentation/login_screen.dart` | takes the address, no longer chooses it |
| `frontend/lib/main.dart`, `frontend/lib/app.dart` | read it once at startup and hand it down |
| `frontend/test/auth/login_screen_test.dart` | follows the parameter |
| `backend/tool/smoke_test.py` | `--web-url`, section 12 moved onto it plus `config.json`, and a CORS section (A3) |
| `doc/architecture/deployment.md` (new), `doc/architecture.md` | A2 |
| `backend/doc/architecture/web-client.md` | deleted |
| `backend/doc/architecture.md` | its index row goes |
| `backend/doc/slices/server/{meta.yml,server.md}` | the slice loses the web subject and the test-resources directory |
| `backend/doc/slices/config/meta.yml`, `backend/doc/slices/README.md:45` | the `WebClientPaths` port goes |
| `doc/toolbox.md` | the compose rows move to the root and name both ports; the browser row becomes the web image, with the curl checks beside it |
| `backend/README.md`, `frontend/README.md`, `README.md:40` | where the stack comes up, and what is on which port |
| `CLAUDE.md:85`, `backend/CLAUDE.md:25`, `frontend/CLAUDE.md:164` | the same command |
| `backend/doc/architecture/testing.md:5` | the same command |
| `frontend/doc/architecture/persistence.md:214-231` | the isolation headers come from the web image now |
| `frontend/tool/golden_path_check.py:29,64,596`, `frontend/test_live/live_backend_sync_test.dart:10,391,393,857` | help text naming `cd ../backend && docker compose` |
| `doc/adr/0037-web-is-a-supported-target.md` | `binds` and `built_note` only |

# Task Checklist

1. **Baseline.** Run every mechanical line of the done gate before the
   first edit and record what was already red (nothing was, at `2c66677`).
2. **Take the client out of the backend.** Delete `WebClientPaths`, its
   test and its stand-in resources; drop the permit rules, the isolation
   headers, the version-filter exemption and `spring.web.resources`; return
   `backend/Dockerfile` to a `backend/` context with no Flutter in it;
   restore `backend/.dockerignore` and delete the root one.
3. **Give the backend a CORS policy** (A1): one allowed origin from
   configuration, the methods and headers the client actually sends, no
   credentials, a preflight max-age. Claim to prove over HTTP: a preflight
   from the configured origin is allowed and one from another origin is
   not.
4. **Build the web image.** `frontend/Dockerfile` and `.dockerignore`, the
   nginx config carrying COOP `same-origin`, COEP `require-corp` and
   `no-cache` with last-modified, and a start-up hook rendering
   `config.json` from `KEEPCLONE_BACKEND_URL`. Claims: the headers are on
   the wire, `config.json` names the URL the variable carried, and
   `sqlite3.wasm` is served as `application/wasm`.
5. **One stack at the root.** Move `docker-compose.yml`, `.env.example` and
   the `.env` ignore line up; add the `web` service; publish
   `${WEB_PORT:-9090}` and `${BACKEND_PORT:-8080}`; pass
   `KEEPCLONE_BACKEND_URL` and `KEEPCLONE_WEB_URL` defaulting from those
   ports. Claim: `docker compose config` renders four concrete values and
   leaves no `${` behind, with and without the ports set.
6. **The client reads its server at startup** (A4). Claims: a `config.json`
   body carrying a backend URL prefills the field; a missing or unparsable
   one leaves it empty and the app still runs; the screen offers whatever
   address it was handed.
7. **`ApiClient` keeps the base path.** Claims: with a server URL carrying
   a prefix, a request goes to the prefix *and* the path; with a bare
   server URL nothing changes; `/sync/snapshots:purge` survives the join.
8. **The checks follow the ports** (A3): `--web-url`, section 12 on it plus
   `config.json`, and the new CORS section on `--base-url`.
9. **Documentation, in the same pass** — every file in the table above.
   ADR-0037 is two fields and nothing else: `built_note` loses its clause
   about the backend still serving the build (the F093 clause stays, and
   `built` stays `partial`), and `binds` drops `backend/Dockerfile` and
   `WebClientPaths.kt` for `frontend/Dockerfile`, `docker-compose.yml`,
   `config/SecurityConfig.kt` (r4's CORS half) and
   `frontend/lib/core/network/api_client.dart` (r4's prefix half).
10. **Run the done gate**, then the by-hand check against a stack of your
    own.

# Boundaries

- **The machine-wide stack is never rebuilt.** `docker compose up --build`
  without `-p` replaces the stack every other worktree is using. The
  by-hand check brings up its own project name on its own ports and takes
  it down with `-v`. After this lands that recipe is run from the
  repository root, because the compose file is there.
- **No operating-system-level keyboard or mouse input, for any reason.**
  F092's by-hand browser check drove X-level clicks and keystrokes and they
  landed in a window that was not the browser. The checks here are `curl`
  and `tool/smoke_test.py`. A browser is opened only through the Claude
  Chrome extension tools, addressed by tab id; where those are not
  connected, the browser check is **skipped and said to be skipped** in
  `50-result.md`, naming what it would have proved.
- **`content_json` stays opaque** (ADR-0001). Nothing here touches sync, and
  a CORS policy is not a reason to look at a body.
- **`auth/` imports no other slice**, and no new cross-slice edge is added
  anywhere: A1 and A4 are both chosen so that
  `backend/doc/slices/*/meta.yml` loses an entry and gains none. `cairn arch
  check` is the check.
- **No SPA fallback in nginx.** There is no router (ADR-0009), so a path the
  build does not carry stays a 404; rewriting one to `index.html` is what to
  add when a router justifies it.
- **`--no-web-resources-cdn` stays** on the build in `frontend/Dockerfile`,
  for the reason F092 gave: CanvasKit from gstatic is unreachable on a
  private network and COEP would refuse it anyway.
- **The API surface does not change.** No endpoint, DTO, status code or
  header the client sends is added, renamed or removed; `API_VERSION` is not
  bumped. A CORS response header is not part of the contract the version
  floor governs.
- **ADR-0037: `binds` and `built_note` only.** The revision is already
  written — do not add another, and do not touch `status`, `built`,
  `rationale`, `alternatives` or the prose above Revisions. `built` stays
  `partial`; F093 is what keeps it there.
- **`doc/design-notes/2026-09-15-web-as-a-supported-target.md` is not
  edited.** A design note is dated thinking and records what was thought
  then (`doc/adr/00-RULES.md`).
- **`golden_path_check.py` and `live_backend_sync_test.dart` change in their
  help text only** — the command that brings a stack up. Their defaults
  (`http://10.0.2.2:8080`, `http://localhost:8080`) are the *backend* port
  and are correct as they stand; no assertion, no step and no argument
  moves.
- **`frontend/web/sqlite3.wasm`, `drift_worker.js` and `artefacts.lock` are
  not touched**, and `test/web_artefacts_test.dart` must keep passing
  unchanged.
- **No new pub.dev dependency.** The config read goes over `package:http`,
  which is already there.

# Definition of done

Establish the baseline first; every line below is about this change.

```sh
cd backend  && ./gradlew test                        # green
cd backend  && ./gradlew test --tests '*Cors*'       # the preflight test
cd frontend && fvm flutter analyze                   # no issues
cd frontend && fvm flutter test                      # green
cd frontend && fvm dart format --set-exit-if-changed lib test
cairn arch check                                     # no findings
cairn adr check                                      # no findings
roady task check                                     # no findings

# the backend carries no client
grep -rn "WebClientPaths" backend/src backend/doc doc                 # nothing
grep -rn "spring.web.resources" backend/src/main/resources            # nothing
grep -rniE "flutter|build/web" backend/Dockerfile                     # nothing
grep -rn "CrossOriginOpenerPolicy" backend/src/main/kotlin            # nothing

# what moved, moved
test -f docker-compose.yml && test ! -e backend/docker-compose.yml
test -f frontend/Dockerfile && test -f frontend/.dockerignore
test -f backend/.dockerignore && test ! -e .dockerignore
test -f .env.example && test ! -e backend/.env.example
grep -rn "backend/docker-compose.yml" --include='*.md' .              # nothing
grep -rn "cd backend && docker compose\|cd ../backend && docker compose" \
    --include='*.md' --include='*.py' --include='*.dart' .            # nothing
grep -rn "web-client.md" --include='*.md' --include='*.yml' .         # nothing

# the compose file renders both ports and both URLs, with and without a shell
docker compose config | grep -E "KEEPCLONE_(BACKEND|WEB)_URL|published"
docker compose config | grep '\${'                                    # nothing
```

By hand, against a stack of your own — never the shared one:

```sh
WEB_PORT=9091 BACKEND_PORT=8091 docker compose -p keepclone-mine up --build -d
curl -sI http://localhost:9091/ | grep -iE 'cross-origin|cache-control|last-modified'
curl -s  http://localhost:9091/config.json
curl -sI http://localhost:9091/sqlite3.wasm | grep -i content-type
curl -sI -X OPTIONS http://localhost:8091/sync/push \
    -H 'Origin: http://localhost:9091' \
    -H 'Access-Control-Request-Method: POST' \
    -H 'Access-Control-Request-Headers: authorization,keepclone-api-version'
curl -sI -X OPTIONS http://localhost:8091/sync/push \
    -H 'Origin: http://evil.example' \
    -H 'Access-Control-Request-Method: POST'
cd backend && python3 tool/smoke_test.py \
    --base-url http://localhost:8091 --web-url http://localhost:9091
docker compose -p keepclone-mine down -v
```

The browser leg — the app on the web port enrolling and writing a note
against the API on the backend port, with the CORS headers in the request
log — is the task's seventh acceptance criterion, and it is done **only**
through the Claude Chrome extension tools by tab id. Where those are not
connected it is **skipped, and `50-result.md` says so**, naming what it
would have proved — that a cross-origin `fetch` survives COEP, and which
storage drift opened — and what stands in its place: the preflight pair
above and the smoke test's CORS section. A skip leaves that one criterion
open for the reviewer to weigh; it is not a reason to drive the desktop's
own windows, and it is not reported as met.

# Risks

| Risk | What would show it |
|---|---|
| Nested compose defaults (`${KEEPCLONE_WEB_URL:-http://localhost:${WEB_PORT:-9090}}`) unsupported by an older Compose | measured working here on Compose v5.4.0; the gate's `docker compose config \| grep '\${'` is what catches a machine where it is not, and the fallback is a tracked `.env` with the four values written out |
| nginx serves `.wasm` as `application/octet-stream`, and the client's database silently falls back to memory | `curl -sI …/sqlite3.wasm` in the by-hand check; `mime.types` in the image is the fix |
| The isolation headers are set but the page is not actually isolated, so drift lands on IndexedDB rather than OPFS | only a browser can answer it; the headers on the wire are what is provable without one, and the skip is stated |
| A cross-origin API call is refused by COEP rather than by CORS | a CORS-mode `fetch` is not a no-cors subresource, so require-corp does not apply to it; unprovable without the browser leg, and named there |
| `KEEPCLONE_BACKEND_URL` defaults to `localhost`, which is wrong for every browser that is not on the Docker host | it is a default, not a guess: `.env.example` and the deployment page say to set both URLs for anything past the local machine |
| An attachment upload's preflight is refused because `Content-Type: application/octet-stream` is not in the allowed headers | the by-hand preflight names the headers the client actually sends; the smoke test's CORS section is what keeps it |
| The first build of the web image downloads a Flutter SDK and takes minutes | expected, the same cost F092's image had; the SDK layer is keyed on `.fvmrc` alone |
| A doc left naming `:8080/` as where the app is | the `grep` lines above, and the toolbox rows rewritten in step 9 |
