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
it is, cache headers that let `flutter_service_worker.js` and the hashed
assets behave, and nothing that rewrites unknown paths, because there is
no router and no deep link yet (ADR-0009). If `F090` lands on a wasm
build, the cross-origin isolation headers are set here.

`docker compose up --build` is machine-wide and shared by every worktree
(`CLAUDE.md`), so whatever builds the client must not make the stack
slower to bring up for someone working on the backend alone.

## Settled with the maintainer on 2026-09-15

- **A Flutter stage in the backend image.** A multi-stage Dockerfile
  builds the client with the SDK `fvm` pins (ADR-0010), so
  `docker compose up --build` serves the app from a clean checkout. The
  first build is slow and the layers cache afterwards; the stage must
  not slow the stack for someone working on the backend alone more than
  a cached layer does.
- **JavaScript build, no isolation headers** (settled on `F090`).

## Open questions

- Whether the smoke test grows a check that `/` serves the app.

# Goal

`docker compose up --build -d` serves the app at `http://localhost:8080/`
and the browser client syncs against the same origin.

# Acceptance Criteria

- The backend serves the web build at `/` and the API is unchanged; no
  CORS configuration exists.
- The build is pinned to the SDK `fvm` pins, and `doc/toolbox.md` says
  how the client reaches the image.
- Cache headers let a redeploy reach an open tab on reload.
- `backend/README.md` and `backend/doc/architecture.md` say what is
  served and from where; `doc/security.md` needs no change, and the task
  says so if that holds.

# Evidence

- ADR-0037 r4 and its alternatives
- `doc/security.md:40` — the hostile-host row
- `backend/README.md` — how the stack comes up
