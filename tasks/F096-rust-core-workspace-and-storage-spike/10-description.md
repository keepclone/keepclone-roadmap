# Stand up the Rust core: crypto first, SQLite natively and in a browser worker

# Abstract

One Rust workspace both shells will consume, proven on the two things
that can sink it: SQLite in a browser worker, and the crypto.

# Context

ADR-0038 rebuilds the client as one Rust core with a DOM shell and a
Flutter shell, derived from P001. Before anything is built on it, two
claims have to survive contact:

- **r5 of ADR-0038**: the core runs in a Web Worker in the browser with
  SQLite over the origin private file system. Most of this is already
  proven: `F090` and `F092` ran sqlite3 compiled to wasm in a worker on
  OPFS under the isolation headers the web image sends, and recorded what
  each browser did. What they did not touch is the Rust side. Native is
  `rusqlite` and boring; `wasm32-unknown-unknown` has no libc, so the
  bundled C does not build for it as-is, and `sqlite-wasm-rs` (a shim and
  an OPFS VFS) is the young crate that closes the gap. This is a build
  check of a day or two, not a research spike, and it comes first because
  it has a fallback with a cost: the core reaching the same official
  sqlite-wasm build F090 used through JS interop, which is a second
  storage backend beside `rusqlite`, the thing r5 wanted to avoid.
- **ADR-0020, as revised**: the same primitives, one implementation.
  XChaCha20-Poly1305, Argon2id with `p=1`, HKDF, X25519, in Rust, reached
  from Flutter through `flutter_rust_bridge` and from the browser through
  `wasm-bindgen`. `doc/encryption.md` is the specification and the Dart
  client the reference; a conformance vector set that both bindings pass
  is what makes the claim checkable.

The workspace is the skeleton the following tasks fill. F096 builds
only what its two claims need: the crypto crate, the storage crate with
a migration mechanism, and a facade that opens storage and runs the
unlock. `reqwest` as the HTTP client on both targets and the five ports
the shell fills — `SecureStore`, `Clock`, `Http`, `Lifecycle`,
`ImageDecode` — are chosen (ADR-0038) and wired by F097, F098, F099 and
F100, not here.

Toolchains are pinned in the repository (ADR-0010): `rust-toolchain.toml`
pins the channel and the `wasm32` target, `Cargo.lock` pins
`wasm-bindgen`, the bridge's generator is pinned to the Dart dependency's
version. `cargo-ndk` arrives with F100. Each command gets a row in
`doc/toolbox.md`; a toolchain command without one is not shipped.

## Decisions taken in preparation

The design session settled the shape (ADR-0038, ADR-0020 revised); the
questions this task carried into the backlog were settled in preparation
without the maintainer, and `30-plan.md` carries each as a plan step.
The ones the maintainer may still veto when running `roady task ready`:

- **Layout**: a Cargo workspace at `core/` beside `frontend/` and
  `backend/`, with `crates/` for the three library crates and `bindings/`
  for the two generated bindings. `frontend/` is not renamed; F100 says
  whether it becomes `mobile/`.
- **The Dart half of the bridge** lives at
  `frontend/packages/keepclone_core/`, because `fvm` runs only inside
  `frontend/`. It is owned by the core's slice registry, not the
  client's, since it is the binding's Dart half and not a client slice.
- **Storage**: `rusqlite` (bundled) natively, `sqlite-wasm-rs` with its
  OPFS synchronous-access-handle pool VFS on wasm, one crate
  target-gated. The JS-interop fallback is taken only on the trigger the
  plan states, as a logged plan correction and an escalation in the
  result, because it is the second backend ADR-0038 r5 wanted to avoid.
- **Vectors** are produced once by a Dart test under `frontend/` from the
  existing Dart crypto, committed under the crypto crate, and consumed by
  `cargo test`, the Dart bridge test and the wasm check.
- **Browser checks** run headless from a node script that serves the
  check page with the headers `frontend/nginx.conf` sends, in Firefox 153
  (installed) and Chromium (fetched by Playwright if the network
  permits). Safari is recorded as not run, as F090 recorded it.
- **Generated bridge code is committed** on both sides, unlike
  `frontend/lib/_gen/`, so `cargo test` needs no code generator
  installed; a done-gate line proves regenerating changes nothing.
- **`binds` on ADR-0038 and ADR-0010** gain the core's paths in this
  task, although frontmatter above `built_note` has so far been the
  maintainer's to edit. Strike it to do it yourself.

# Goal

A Rust workspace that compiles to a native library and to wasm, opens a
SQLite database on both, runs the crypto suite on both against one vector
set, and is reachable from a Dart test and from a browser page.

# Acceptance Criteria

- `cargo test` covers the crypto suite against vectors derived from the
  Dart client; the same vectors pass through the Flutter binding and the
  wasm binding.
- A SQLite database opens, migrates and survives a worker reload in a Web
  Worker on the origin private file system, in Chromium and Firefox,
  against the web image's headers; Safari is recorded as not run here.
- The Argon2id unlock at the settled cost is measured in the worker and
  the number written next to ADR-0037's.
- Every toolchain command has a `doc/toolbox.md` row and is pinned in the
  repository.
- `doc/architecture.md` gains the core's page; the slice registry gains
  the core's slices (`cairn arch check` passes).

# Evidence

- ADR-0038 r2, r3, r5; ADR-0020 as revised on 2026-09-16
- `doc/design-notes/2026-09-16-one-core-thin-shells.md`, forks 1 and 2
- `doc/adr/0037-web-is-a-supported-target/unlock-measurement.md`, the
  number the worker is compared against
- `F090` and `F092` results: how a browser was checked by hand, and that
  the headers alone moved the storage onto OPFS
