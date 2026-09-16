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

The workspace is the skeleton the following tasks fill (F097 document,
F098 sync). `reqwest` is the HTTP client on both targets. Ports the shell
fills: `SecureStore`, `Clock`, `Http`, `Lifecycle`, `ImageDecode`.

Toolchains are pinned in the repository (ADR-0010): `rust-toolchain.toml`,
`cargo-ndk`, the bridge's generator, the `wasm32` target and
`wasm-bindgen`. Each command gets a row in `doc/toolbox.md`; a toolchain
command without one is not shipped.

## Open questions

- Whether `sqlite-wasm-rs` builds and reaches OPFS through the synchronous
  access handle pool from the Rust module, or the core takes the JS
  interop fallback; checked in Chromium and Firefox against the headers
  the web image already sends, with Safari recorded as F090 recorded it.
- Whether the Argon2 unlock in a wasm worker lands well under the three
  seconds ADR-0037 accepted on the main thread, which it should.
- The repository layout: `core/` beside `frontend/` and `backend/`, with
  the shells following in F099 and F100; whether `frontend/` is renamed
  `mobile/` then.

# Goal

A Rust workspace that compiles to a native library and to wasm, opens a
SQLite database on both, runs the crypto suite on both against one vector
set, and is reachable from a Dart test and from a browser page.

# Acceptance Criteria

- `cargo test` covers the crypto suite against vectors derived from the
  Dart client; the same vectors pass through the Flutter binding and the
  wasm binding.
- A SQLite database opens, migrates and survives a reload in a Web Worker
  on the origin private file system, in Chromium and Firefox, against the
  web image's headers; Safari's result is recorded either way.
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
