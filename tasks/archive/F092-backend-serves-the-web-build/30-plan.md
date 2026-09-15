# Plan — F092: serve the web build from the backend

## Analysis

### What the image is today

`backend/Dockerfile` is two stages, both rooted in `backend/`:
`eclipse-temurin:25-jdk` builds `app.jar` with the wrapper, and
`eclipse-temurin:25-jre` runs it. `backend/docker-compose.yml` builds it
with `build: .`, so **the build context is `backend/` and cannot reach
`frontend/`** — that is the first thing this task has to move.

`backend/.dockerignore` excludes `build/`, `.gradle/`, `doc/`, `*.md`,
`.idea/`. Those patterns are rooted at the context, so they stop meaning
what they mean today the moment the context moves up.

### What the server answers today

Two rails stand between a browser and a file at `/`, and **both refuse
before anything static can be served**:

```text
SD  a browser asking for the app, on the chain as it stands
GET /                 ApiVersionFilter   no Keepclone-Api-Version  -> 426
GET /flutter_bootstrap.js  SecurityConfig  anyRequest().authenticated() -> 401
```

- `server/ApiVersionFilter.shouldNotFilter` exempts exactly two
  prefixes, `/server/info` and `/actuator/health`. Everything else must
  declare `Keepclone-Api-Version`; a browser loading a page declares
  nothing (ADR-0029 §2).
- `config/SecurityConfig` permits `GET /server/info`,
  `POST /accounts`, `POST /auth/enrol` and `/actuator/health**`, then
  `anyRequest().authenticated()`. It already carries
  `.cors { it.disable() }`, which ADR-0037 r4 is the reason for.

So the client's surface has to be named in two places, and the two must
not drift — which is what fixes where that list lives (assumption A3).

### What `flutter build web` emits

Measured in this checkout, `fvm flutter build web --no-web-resources-cdn`
(28 MB total):

```text
index.html  flutter_bootstrap.js  flutter.js  main.dart.js (4.5 MB)
flutter_service_worker.js  version.json  manifest.json  favicon.png
sqlite3.wasm  drift_worker.js       assets/ (2.3 MB)  canvaskit/ (20 MB)  icons/
```

**No filename carries a content hash.** A long-lived `Cache-Control`
therefore strands an open tab on old code, which is what the cache
criterion is about.

**The default build fetches CanvasKit from `https://www.gstatic.com`.**
`flutter_bootstrap.js` resolves the CanvasKit base to
`https://www.gstatic.com/flutter-canvaskit/<engineRevision>` unless the
build sets `useLocalCanvasKit`. Verified here: the plain build has no
such key; `--no-web-resources-cdn` emits
`"useLocalCanvasKit":true` into the inline `buildConfig`. A self-hosted
install that phones Google on every cold load contradicts r4's "one URL"
and fails on a LAN with no internet, and under COEP (A1) it would be
blocked outright. The flag is not optional for this task.

### What ADR-0037 leaves to this task

r3 says the database lives in the origin private file system. F090 could
not get there and the Revisions entry says why: OPFS wants cross-origin
isolation, "the `Cross-Origin-Opener-Policy` / `Cross-Origin-Embedder-
Policy` pair that F092 would be the one to set — so *who serves it*
decides the storage as well as the URL". The record does not settle it;
assumption A1 does.

`built_note` still reads "the backend does not serve the build yet
(F092)". `built` stays `partial` because F091 is not done.

### What nothing here touches

`frontend/lib/platform_storage_web.dart` probes and takes whatever drift
finds; it branches on none of it. The headers change what drift *can*
find — the Dart side needs no edit for A1.

---

## Assumptions

The maintainer was not available during preparation. Each of these is a
decision the plan makes, with what to do instead if it is reversed. They
are what to read first at `roady task ready F092`.

### A1 — this task sets the cross-origin isolation headers

**decided** — yes, on 2026-09-15 by the session driving the task on the
maintainer's instruction: `same-origin` / `require-corp`. The maintainer's
"no isolation headers" was an answer about the compile target, not about
storage; setting them is what gives r3 its origin private file system.

**Recommendation: yes.** `Cross-Origin-Opener-Policy: same-origin` and
`Cross-Origin-Embedder-Policy: require-corp`.

- ADR-0037 r3 says OPFS and the built system is on `sharedIndexedDb`.
  The header pair is the whole distance between them, and it is this
  side's to set — r3 stays aspirational until somebody does.
- Once `--no-web-resources-cdn` lands, every byte the page loads is
  same-origin, and `require-corp` allows same-origin subresources
  without a CORP header. So isolation costs the app nothing it can see.
- `credentialless` is not taken: it buys tolerance for cross-origin
  subresources this app does not load, and Safari does not have it.
- It obliges the by-hand browser check to confirm three things:
  `crossOriginIsolated` is true, drift reports the origin private file
  system, and adding a picture from the gallery still works on the
  served origin.

**if_no** — drop the two headers. The origin stays on `sharedIndexedDb`,
which is drift's own fallback and costs nothing else; the storage
criterion is then met by recording in ADR-0037's revision that r3's OPFS
is not reached on a served origin and why. Nothing else in the plan
changes.

### A2 — the web build offers the page's own origin as the server

**decided** — yes, web only, on 2026-09-15 by the session driving the
task: an emulator alias is wrong in every browser.

**Recommendation: yes**, on the web build only.
`frontend/lib/auth/presentation/login_screen.dart` prefills
`http://10.0.2.2:8080`, the Android-emulator alias for the host. In a
browser that address is wrong for everyone, and one URL is the point of
r4: the page already knows where it came from. The origin reaches the
screen the way everything else there does — handed in, not read from a
global, so a widget test can state it (ADR-0022).

**if_no** — leave the field as it is. The goal still holds, because the
user types the origin they already have in the address bar, and the new
toolbox row says to.

### A3 — the client's surface is one list, and it lives in `server/`

**decided** — yes, on 2026-09-15 by the session driving the task: one
constant does not earn a slice.

**Recommendation:** a single `WebClientPaths` in
`backend/src/main/kotlin/com/keepclone/backend/server/`, read by both
`SecurityConfig` (permit) and `ApiVersionFilter` (exempt).

- The list must be one list; two copies of "what the browser may fetch
  without a token" is the drift this repo writes registries to prevent.
- It cannot live in `config/`: nothing imports `config/`, by design
  (`backend/doc/slices/config/config.md`), and `server → config` would
  be the first arrow into it.
- `server/` already answers "what this deployment serves anonymously" —
  `/server/info` and the filter's two exemptions — and the second
  consumer of the list *is* that filter. `config → server` is an
  existing edge; only its `via` list grows, which is what ADR-0025 means
  by a slice being reached through a named call.

**if_no** — cut a new `web` slice owning
`…/backend/web/**`, and declare `config → web` and `server → web` in
the registry. That is the textbook capability cut and the right answer
the moment the serving side grows code of its own (a resource handler, a
header filter, an index rewrite). Today it would be a slice holding one
constant.

---

## Implementation Strategy

```text
CD  the image after this task
context = repository root
  frontend/.fvmrc ─┐
                   ├─▶ [web]   debian-slim + flutter @ pin
  frontend/**  ────┘             flutter build web --no-web-resources-cdn
                                        │  build/web
  backend/**   ─────▶ [build]  temurin-jdk, ./gradlew bootJar
                                        │  app.jar
                                        ▼
                     [runtime] temurin-jre   /app/app.jar
                                             /app/web  ◀── COPY --from=web
```

**The Flutter stage takes its version from `frontend/.fvmrc`**, cloning
`flutter/flutter` at that tag into a `debian:bookworm-slim` base rather
than installing `fvm` or taking a third-party Flutter image. ADR-0010's
point is that the pin travels with the repository; reading `.fvmrc` at
build time keeps **one** pin. A `ghcr.io/cirruslabs/flutter:<v>` base
would be a new dependency whose tag is a second copy of the pin, and
installing `fvm` in the image would need a Dart to run it before there
is one. The stage runs as root, so it needs
`git config --global --add safe.directory` for the SDK clone.

**Layer order is the stage's whole job**, mirroring the comment the
Gradle stage already carries: `.fvmrc` → clone → `flutter precache
--web`; then `pubspec.yaml` + `pubspec.lock` → `flutter pub get`; then
the rest of `frontend/` → build. A backend-only edit invalidates none of
them, and the SDK download is paid once per machine because the daemon's
cache is machine-wide, like the stack.

**Serving is configuration, not code.** `spring.web.resources.static-
locations` pointed at the copied directory gives `/` its `index.html`
through Boot's welcome-page mapping, and
`spring.web.resources.cache.cachecontrol.no-cache` plus
`use-last-modified` gives every file revalidate-and-304 — correct for
output with no content hashes, and cheap. No `WebMvcConfigurer` is
needed. It is Spring's own property rather than a `keepclone.*` one
because no Kotlin reads it. A `bootRun` server has no such directory and
simply serves nothing, which is what keeps the backend-only loop
unchanged.

**The headers go on the security chain** (A1), through
`headers { crossOriginOpenerPolicy …; crossOriginEmbedderPolicy … }`.
They land on API responses too, where they are meaningless and harmless;
a second filter scoped to the client's files would be more machinery for
no gain.

**Shapes rejected**

- *Package the web build into the jar* (`src/main/resources/static`).
  Gradle would have to depend on a Flutter build, so `./gradlew bootJar`
  would stop working on a machine without Flutter.
- *Compose `additional_contexts`* instead of moving the context up. It
  keeps the context at `backend/`, but needs buildx, and how
  `.dockerignore` applies to a named extra context is exactly the
  subtlety that turns into a multi-gigabyte upload nobody notices.
- *Invert the security chain* to "every GET not under an API prefix is
  public". It never breaks when Flutter changes its output, and it makes
  a future endpoint added outside those prefixes anonymous — silently.
  The positive list fails the other way: loudly, at the browser check.
- *An SPA fallback* rewriting unknown paths to `index.html`. There is no
  router and no deep link (ADR-0009); an unknown path stays refused.

## Files to Modify

| File | Why |
|---|---|
| `backend/Dockerfile` | the Flutter stage; every `COPY` re-rooted to the repository root; the runtime stage takes `/app/web` |
| `backend/docker-compose.yml` | `context: ..`, `dockerfile: backend/Dockerfile` |
| `.dockerignore` (new, repo root) | what `backend/.dockerignore` said, re-rooted, plus the frontend's outputs |
| `backend/.dockerignore` | deleted — no longer read from this context |
| `backend/src/main/resources/application.yml` | static locations and cache control |
| `…/backend/server/WebClientPaths.kt` (new) | the one list of what the browser may fetch anonymously (A3) |
| `…/backend/server/ApiVersionFilter.kt` | exempt that surface from the version floor |
| `…/backend/config/SecurityConfig.kt` | permit that surface; the two isolation headers (A1) |
| `backend/src/test/…` | the served surface, driven over HTTP |
| `backend/tool/smoke_test.py` | the app is served, and the API did not move |
| `frontend/lib/auth/presentation/login_screen.dart` (+ its test) | the page's own origin as the default server (A2) |
| `backend/doc/slices/server/meta.yml`, `server/server.md`, `slices/README.md` | the slice grows a subject and a `via` entry (A3) |
| `backend/doc/architecture.md` + a new page under `architecture/` | what is served and from where |
| `backend/README.md` | the app is at `/`; what "a stack of your own" now builds |
| `frontend/README.md` | the build line gains the flag and the reason |
| `doc/toolbox.md` | the build row gains the flag; a new by-hand row for the browser against the stack |
| `doc/adr/0037-web-is-a-supported-target.md` | `built_note`, and a Revisions entry |
| `frontend/doc/architecture/persistence.md` | which storage a served origin lands on |

## Task Checklist

1. **Take the baseline** before the first edit: `./gradlew test`,
   `fvm flutter analyze`, `fvm flutter test`, `cairn arch check`, and
   the smoke test against a stack of your own. Every mechanical line in
   the gate is about this change, so it has to be known-green first.
2. **Move the build context to the repository root** — compose, the
   Dockerfile's `COPY` paths, the root `.dockerignore` — and prove the
   image still builds and the stack still comes up, with no Flutter
   stage yet. One reversible step, so a path mistake is isolated.
3. **Add the Flutter stage** and copy `build/web` into the runtime
   image. Claim: a backend-only edit followed by `up --build` does not
   re-run it.
4. **Serve it**: static locations, cache control, `WebClientPaths`, the
   permit rules and the version-filter exemption. Claim: `/` and each
   file in the surface answer 200 with no token and no version header,
   while every API path answers exactly as before.
5. **Set the isolation headers** (A1). Claim: the served page reports
   `crossOriginIsolated`, and drift lands on the origin private file
   system rather than `sharedIndexedDb`.
6. **Default the server field to the page's origin** on web (A2).
7. **Extend the smoke test**: the app is served anonymously, an unknown
   path is not answered with the app, and the version floor still
   refuses an API call that declares nothing.
8. **Add the backend test** for the served surface, driving HTTP the way
   the other API tests do.
9. **Update the documents** in the same pass, in this order: the slice
   registry and `cairn arch check`, then the backend architecture page,
   the two READMEs, the toolbox rows, ADR-0037's `built_note` and
   Revisions entry, and persistence.md's storage sentence.
10. **Run the gate**, including the by-hand browser check, and record in
    `50-result.md` which storage the browser reported and whether
    `doc/security.md` needed anything.

## Boundaries

- **`.cors { it.disable() }` stays, and no CORS configuration appears.**
  No `CorsConfigurationSource`, no `addCorsMappings`, no `@CrossOrigin`.
  Same origin is the decision (ADR-0037 r4); a CORS policy would be the
  alternative it rejected.
- **`anyRequest().authenticated()` stays the last rule in the chain.**
  The client's surface is permitted by an explicit positive list. Do not
  invert the chain into "everything outside the API prefixes is public".
- **Nothing rewrites an unknown path.** No `ResourceResolver` fallback,
  no error-page forward to `index.html`. There is no router (ADR-0009).
- **`ApiVersionFilter` keeps its two existing exemptions and its place**
  before `DeviceTokenAuthFilter`. It gains the client's surface and
  nothing else; the floor still answers before authentication does
  (ADR-0029 §2).
- **Gradle stays Flutter-free.** `./gradlew bootJar` and `./gradlew test`
  must still run on a machine with no Flutter and no Dart. The web build
  is copied in by Docker, never produced or packaged by the Gradle
  build.
- **The shared stack on `:8080` is never rebuilt.** Everything runs as
  `BACKEND_PORT=8091 docker compose -p keepclone-mine`, and is taken
  down with `-v` afterwards.
- **No wire change.** No endpoint, DTO, status code, error code or
  header on the API moves. `backend/…/sync/**`, `…/attachment/**`,
  `…/auth/**`, `…/account/**` and `frontend/lib/sync/**` are not
  touched.
- **`frontend/web/sqlite3.wasm` and `frontend/web/drift_worker.js` are
  not refreshed or upgraded.** They are committed release artefacts
  pinned by hand to `pubspec.lock`, and a mismatch is invisible to every
  test (`frontend/doc/architecture/persistence.md`).
- **`frontend/lib/platform_storage_web.dart` is not edited.** drift
  probes and picks; A1 changes what it can pick, not how it picks.
- **ADR-0037's `rationale` is not edited.** The record carries
  `preference` claims that are the maintainer's, so an agent may add a
  Revisions entry and correct `built_note`, and nothing above them
  (`doc/adr/00-RULES.md`).
- **`doc/security.md`'s threat table is not edited.** "Serve modified
  client code (web) — fatal" is already the row for a host that serves
  the code, and this task puts the code on the host that already holds
  the ciphertext, which is r4's own argument. Say so in the result
  rather than restating it there.
- **No new pub.dev or Gradle dependency.**

## Definition of done

Green before the first edit, and green after — every line below is about
this change.

```sh
cd backend  && ./gradlew test                    # all green
cd frontend && fvm flutter analyze               # no issues
cd frontend && fvm flutter test                  # all green
cairn arch check                                 # no findings

# the app is whole and local
cd frontend && fvm flutter build web --no-web-resources-cdn
grep -c '"useLocalCanvasKit":true' frontend/build/web/flutter_bootstrap.js   # 1

# no CORS policy was introduced. `CrossOrigin` alone cannot be the term:
# A1's own headers are CrossOriginOpenerPolicy and
# CrossOriginEmbedderPolicy, so the annotation is what to look for.
grep -rn "CorsConfigurationSource\|addCorsMappings\|@CrossOrigin" \
    backend/src/main/kotlin                      # returns nothing

# A stack of your own, never the shared one. BACKEND_PORT only moves the
# published port, so what these lines prove on 8091 is what the goal
# claims on 8080.
cd backend && BACKEND_PORT=8091 docker compose -p keepclone-mine up --build -d
cd backend && python3 tool/smoke_test.py --base-url http://localhost:8091
                                                 # every check passes
curl -sI  http://localhost:8091/ | grep -i 'cache-control\|cross-origin-'
                                                 # no-cache; COOP and COEP (A1)
curl -s -o /dev/null -w '%{http_code}\n' http://localhost:8091/no-such-path
                                                 # not 200
cd backend && docker compose -p keepclone-mine down -v
```

**By hand, in a browser against that stack** — the new toolbox row, and
the only check that can see any of it:

- the app loads at `http://localhost:8091/`, enrols, unlocks and syncs
  against that same origin, with nothing in the network panel leaving it
- `crossOriginIsolated` is true and drift reports the origin private
  file system (A1)
- a picture added from the file picker attaches, seals and uploads
- a rebuild of the stack reaches the open tab on a plain reload

## Risks

- **The first image build downloads a Flutter SDK.** Minutes, once per
  machine. What shows the stage is keyed wrong: a second `up --build`
  after a backend-only edit that runs it again.
- **A stale `.dockerignore` lets the frontend's outputs into the
  context.** `frontend/build` is 1.9 GB and `frontend/.dart_tool`
  624 MB in this checkout. What shows it: the context-transfer line on
  the first build.
- **COEP blocks something in the load path** (A1). CanvasKit from
  gstatic is the known one and the flag answers it; the file input and
  the picked-image path are the ones to look at by hand. The symptom is
  a blank page or a picture that will not attach, on the served origin
  only — never in a test.
- **Spring Security writes its own `Cache-Control` on any response that
  does not already carry one** (`no-cache, no-store, must-revalidate`),
  and `no-store` would re-download 4.5 MB of `main.dart.js` on every
  reload. Read the header off the wire, not off the configuration.
- **The positive surface list forgets a file Flutter emits.** It fails
  closed — 401, and the app does not start — so the browser check finds
  it immediately. A Flutter upgrade that renames an output file is the
  case to remember it for; the new architecture page is where that
  belongs.
- **A path missed when the context moved up.** Loud: the build fails.
- **`flutter pub get` in the stage resolves differently from the
  checkout.** `pubspec.lock` is copied with `pubspec.yaml` precisely so
  it cannot; a drift here would show as a browser-only failure on an
  image whose Dart compiled clean.
