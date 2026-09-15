# Serve the web build from the backend

# Abstract

A self-hosted install should be one URL, and a client on another origin
needs CORS

# Context

ADR-0037 r4: the backend serves the web build at its root. Same origin
means no CORS policy, one URL for a self-hoster, and a trust boundary
that stays where it is, since the host that holds the ciphertext already
serves the code (`doc/security.md`, the hostile-host row).

What that is on the backend: static resources at `/` with the API where
it is, cache headers that let a redeploy reach an open tab — nothing
`flutter build web` emits carries a content hash in its name, so a
long-lived cache would strand one — and nothing that rewrites unknown
paths, because there is no router and no deep link yet (ADR-0009).

`docker compose up --build` is machine-wide and shared by every worktree
(`CLAUDE.md`), so whatever builds the client must not make the stack
slower to bring up for someone working on the backend alone.

## What F090 left here

Two findings from the browser run, recorded in ADR-0037's Revisions
entry and in `frontend/doc/architecture/persistence.md`:

- **Who serves it decides the storage, not only the URL.** drift landed
  on `sharedIndexedDb` rather than the origin private file system r3
  names, because OPFS wants either a shared worker that may spawn a
  dedicated one (Firefox alone) or cross-origin isolation — the
  `Cross-Origin-Opener-Policy` / `Cross-Origin-Embedder-Policy` pair,
  which is the serving side's to set, and therefore this task's.
- **The browser refused persistent storage** on a fresh profile. That is
  r2 working as written — a wiped origin is a new device — and needs
  nothing here.

## Settled with the maintainer on 2026-09-15

- **A Flutter stage in the backend image.** A multi-stage Dockerfile
  builds the client with the SDK `fvm` pins (ADR-0010), so
  `docker compose up --build` serves the app from a clean checkout. The
  first build is slow and the layers cache afterwards; the stage must
  not slow the stack for someone working on the backend alone more than
  a cached layer does.
- **A JavaScript build, no `--wasm`** (settled on `F090`). The isolation
  headers were settled there against the *compile target*; the finding
  above reopens them for the *storage*, and the plan answers that as its
  first assumption.

# Goal

`docker compose up --build -d` serves the app at `http://localhost:8080/`
and the browser client syncs against the same origin.

# Acceptance Criteria

- The backend serves the web build at `/` and the API is unchanged; no
  CORS configuration exists.
- The build is pinned to the SDK `fvm` pins, and `doc/toolbox.md` says
  how the client reaches the image.
- Cache headers let a redeploy reach an open tab on reload.
- **A cold load leaves the origin for nothing.** Everything the page
  needs is served by this host, so an install on a private network with
  no internet at all still starts.
- **The smoke test says the app is served**: `/` answers without a token
  and without a version header, an unknown path is not answered with the
  app, and every check it already makes still passes.
- **Which storage the served origin gets is written down** where
  ADR-0037's revision left that question, and matches what a browser
  reports against the stack.
- `backend/README.md` and `backend/doc/architecture.md` say what is
  served and from where; `doc/security.md` needs no change, and the task
  says so if that holds.

# Evidence

- ADR-0037 r4 and its alternatives; its 2026-09-15 Revisions entry for
  the storage finding
- `doc/security.md:40` — the hostile-host row
- `backend/README.md` — how the stack comes up
