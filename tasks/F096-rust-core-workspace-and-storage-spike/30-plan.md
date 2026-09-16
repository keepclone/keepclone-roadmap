# Plan: F096

Four phases, sequential on one branch, each run by a fresh agent that
starts from `40-log.md` and the handoff line at the end of its
predecessor's phase. A phase is finished when its handoff holds, not
when its steps are ticked.

# Analysis

## What exists

```yaml
crypto, Dart:
  frontend/lib/core/crypto/crypto_suite.dart:
    - CryptoSuite            # the narrow interface (ADR-0020 "Library")
    - Aead1CryptoSuite       # package:cryptography behind it
    - stretchPassphrase      # Argon2id; PassphraseCost m=65536 t=2 p=1
    - deriveFromHighEntropy  # HKDF-SHA256(secret, no salt, info) -> 32 B
    - seal / open            # XChaCha20-Poly1305, 24-byte nonce, aad
    - newIdentityKeyPair     # X25519
  frontend/lib/core/crypto/hkdf.dart:
    - hkdfSha256             # RFC 5869, written out, RFC vectors in test
  frontend/lib/auth/domain/keyring_vault.dart:
    - KeyringVault.create / withPassphrase / unlock / withoutPassphrase
                             # the keyring wrapped under the recovery
                             # code (HKDF, info 'keepclone-keyring') and
                             # under a passphrase (Argon2id, 16 B salt)
  frontend/lib/auth/domain/key_material.dart:  KeyMaterial, KeyringWrap
  frontend/lib/auth/domain/keyring.dart:       Keyring (encode/decode)
  frontend/lib/sync/domain/record_ids.dart:    RecordIds  # id_key ->
                             # settings id, HKDF(id_key,"settings",16)
                             # shaped as a v4 UUID
  frontend/test/core/argon2id_vector_test.dart: the C library's vectors
  frontend/test/core/hkdf_test.dart:            the RFC's vectors

storage, browser (what F090/F092 proved):
  - sqlite3 compiled to wasm runs in a worker on OPFS once the page is
    cross-origin isolated; the two headers were the whole distance
  - frontend/nginx.conf sends, with `always`:
      Cross-Origin-Opener-Policy: same-origin
      Cross-Origin-Embedder-Policy: require-corp
      Cache-Control: no-cache
  - neither task ran Safari or Firefox; both were checked by hand in a
    desktop browser, no tab-scoped tooling in the workflow (F092 follow-up)

the unlock, measured (ADR-0037 detail file):
  - release build, main thread, Brave 151: ~3.1 s at m=64 MiB t=2 p=1

toolchains on this machine:
  rustc/cargo 1.98.1 (stable), rustup 1.29.1, target wasm32-unknown-unknown
  wasm-pack 0.15.0 (~/.cargo/bin), node 22.14.0, npm 10.9.2
  Firefox 153.0.4 at /usr/bin/firefox; no Chromium; no Playwright cache
  Flutter 3.32.0 via fvm (frontend/.fvmrc), Dart SDK ^3.8
  no flutter_rust_bridge_codegen, no wasm-bindgen CLI, no cargo-ndk

crate versions on crates.io at preparation (pin what resolves then):
  rusqlite 0.40.x (bundled), sqlite-wasm-rs 0.5.x,
  chacha20poly1305 0.11, argon2 0.6, hkdf 0.13, sha2 0.11, x25519-dalek 3,
  wasm-bindgen 0.2.x, flutter_rust_bridge 2.13.0 (Phase C pinned 2.12.0
  because 2.13.0's Dart package needs SDK >=3.9.2 and Flutter 3.32.0
  shipped Dart 3.8.0; at review the maintainer bumped Flutter to 3.41.2
  in frontend/.fvmrc and the pin moved back to 2.13.0 on all three sides)
```

## What governs the new paths

`cairn context core/`, `cairn context frontend/packages/keepclone_core/`
and `cairn context doc/toolbox.md` each answer: outside every registry,
no record binds, no trap. What binds by subject instead:

- ADR-0038 r2, r5 (the shape), ADR-0020 as revised (one implementation of
  the primitives; `p=1`), ADR-0010 (pins travel with the repository),
  ADR-0001 (nothing here touches the server)
- `doc/encryption.md` is the specification the Rust crate implements;
  it is not edited by this task except where it names the Dart file as
  the reference implementation (see Files)
- `doc/architecture/slices/schema.yml`: a third component is one
  `registries:` block and a directory. Language follows the extension
  and only `.dart` and `.kt` are opened, so **a `.rs` file is owned but
  its imports are not read** — the core registry's `may_depend_on` is
  recorded and Cargo's crate graph is what enforces it. A Dart source
  root named `lib` with a `pubspec.yaml` beside it resolves its own
  `package:` prefix; `frontend/lib` importing `package:keepclone_core/`
  resolves to nothing in the client's scan, which is why the done gate
  greps for it.
- `doc/toolbox.md`: a row is a `###` heading that is the command, a
  `**Who**` and `**Reference**` line, prose saying what question it
  answers and what it cannot see, and an `sh` block of the invocations
  actually typed. Rows go under one of the two question sections and the
  index at the top of the page is those two sections, so a new row needs
  no index edit.

# Implementation Strategy

## Shape

```text
CD  the workspace after F096                      (dashed: generated)

 core/
   Cargo.toml  rust-toolchain.toml  .cargo/config.toml  CLAUDE.md
   crates/
     keepclone-crypto     aead-1: seal/open, stretch, hkdf, x25519,
                          keyring wrap/unwrap, record ids; vectors/
     keepclone-storage    Storage: open, migrate, meta table
                          [native] rusqlite bundled
                          [wasm32] sqlite-wasm-rs, OPFS SAH pool VFS
     keepclone-core       the facade the bindings expose:
                          open_storage, migrate, unlock, meta get/set
   bindings/
     flutter/             cdylib + staticlib; frb api module;
                          frb_generated.rs (committed) ┄┄┐
     wasm/                cdylib, wasm-bindgen; check/    │
       check/             worker.js, page, serve script   │
   doc/architecture.md, doc/architecture/, doc/slices/    │
                                                          │
 frontend/packages/keepclone_core/                        │
   pubspec.yaml  flutter_rust_bridge.yaml                 │
   lib/src/rust/ (committed, generated) ┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┘
   test/crypto_vectors_test.dart   loads the host .so
```

Crate dependencies point one way: `keepclone-core` → `keepclone-crypto`,
`keepclone-storage`; both bindings → `keepclone-core` only. The bindings
re-export nothing of the inner crates; a shell sees the facade.

## The crypto crate

RustCrypto throughout, one implementation of `aead-1`
(`doc/encryption.md` §Suite): `chacha20poly1305` (XChaCha20Poly1305),
`argon2` (Argon2id, parameters taken from the wrap, never compiled in),
`hkdf` + `sha2`, `x25519-dalek`; `zeroize` on key material, `serde` +
`serde_json` for the keyring and key-material documents, `base64` for
base64url without padding. `#![forbid(unsafe_code)]`.

Public surface, mirroring the Dart `CryptoSuite` so the vectors map one
to one and the facade needs no adapter:

```yaml
stretch_passphrase(passphrase, salt, cost) -> [u8; 32]
derive_from_high_entropy(secret, info)     -> [u8; 32]
seal(key, plaintext, aad)                  -> Sealed{nonce, ciphertext}
seal_with_nonce(key, nonce, plaintext, aad) # what a vector needs; seal
                                            # draws a random nonce
open(key, sealed, aad)                     -> Vec<u8> | DecryptionFailure
new_identity_key_pair()                    -> (private, public)
public_key_of(private)                     -> public  # for the vector
keyring: unlock(material, secret) -> Keyring
         create(), with_passphrase(), without_passphrase()
record_ids: settings_id(id_key) -> String
```

Rejected: exposing only the facade's `unlock` and testing primitives
through it — a failing vector would then not say which primitive moved.
Rejected: `sodium`/`libsodium-sys` — the C build for two targets,
against ADR-0010 and ADR-0020's own reasoning.

## The vectors

Produced once, from the Dart client, by
`frontend/test/core/crypto_vectors_test.dart`. In the default suite the
test **reads** each committed file, recomputes every deterministic
output and opens every sealed one, which keeps the reference honest
against a `package:cryptography` upgrade. With `CRYPTO_VECTORS_WRITE=1`
in the environment it **writes** them instead: keys, salts, plaintexts
and secrets are constants in the test, and only what Dart draws itself
— a nonce, a keypair — changes between two writes. Committed at
`core/crates/keepclone-crypto/vectors/`, JSON, binary fields base64url
without padding as the wire does:

| File | Dart source | Covers |
|---|---|---|
| `argon2id.json` | `Aead1CryptoSuite.stretchPassphrase` | one entry at the settled cost m=65536 t=2 p=1; several at a cheap cost (m=1024 t=1 p=1) so `cargo test` is not the unlock repeated |
| `hkdf_sha256.json` | `hkdfSha256`, `deriveFromHighEntropy` | the RFC 5869 cases `hkdf_test.dart` already holds, plus secret/info pairs |
| `xchacha20poly1305.json` | `Aead1CryptoSuite.seal` / `open` | key, the nonce Dart drew, plaintext, aad, ciphertext; empty aad and empty plaintext among them; one entry that must fail to open under a changed aad |
| `x25519.json` | `newIdentityKeyPair` | private → public. No shared-secret vector: the Dart client performs no agreement (sharing is unbuilt) |
| `keyring_wrap.json` | `KeyringVault.create`, `withPassphrase`, `unlock` | a keyring document, its recovery code, a passphrase, the resulting `KeyMaterial` JSON with both wraps, one at the settled cost and one at the cheap cost |
| `record_ids.json` | `RecordIds` | id_key → settings record id |

The record and blob envelopes (`sync_codec.dart`, `blob_envelope.dart`)
are wire formats and F098's; they get no vector here (Boundaries).

## Storage

One crate, `rusqlite` on both targets, target-gated only where the
file lives (corrected in Phase B — `rusqlite` 0.40's own default feature
`ffi-sqlite-wasm-rs` swaps `libsqlite3-sys` for `sqlite-wasm-rs` on
wasm32, so no raw FFI and no `unsafe` is ours):

```rust
#[cfg(not(wasm32))] mod native;  // rusqlite "bundled"; VFS "unix"
#[cfg(wasm32)]      mod web;     // rusqlite over sqlite-wasm-rs;
                                 // sqlite-wasm-vfs 0.2 sahpool, installed
                                 // once per worker, async
```

Both expose the same `Storage` type: `open(location)`, `migrate()`,
`get(key)`, `set(key, value)`, `close()`, `vfs_name()`. Migration 0001 creates
`meta(key TEXT PRIMARY KEY, value TEXT NOT NULL)` and the crate keeps
the applied version in `PRAGMA user_version`. That table is not a probe
to be deleted later: a schema needs a place for its own bookkeeping and
F097 adds tables beside it.

On wasm the OPFS synchronous-access-handle pool VFS is installed once
per worker before the database opens. It is not in `sqlite-wasm-rs` 0.5.5
itself (corrected in Phase B): the VFSes moved to the sibling crate
`sqlite-wasm-vfs` 0.2 (`sahpool` module), which is the second wasm-only
dependency. It exists only in a dedicated worker, which is why the check
page never opens a database on the main thread (ADR-0038 r5). The C
build needs a system clang that targets wasm32 and accepts C23
attributes (`-std=gnu2x`, set for the target in `core/.cargo/config.toml`).

**Random bytes on wasm.** RustCrypto draws through `getrandom`; on
`wasm32-unknown-unknown` that crate needs its JavaScript backend chosen
at build time, which `core/.cargo/config.toml` does for the target
(`--cfg getrandom_backend="wasm_js"` with the matching feature on the
dependency). Expect the first wasm build to fail on exactly this and fix
it there, not by a `js-sys` shim in the crypto crate.

**The fallback and its trigger.** JS interop to the official sqlite-wasm
build (`@sqlite.org/sqlite-wasm`, the same sqlite3 F090 ran through
drift) is taken when, within Phase B's own budget of one working day on
the storage half, either `sqlite-wasm-rs` does not compile for the
target and the fix is not a version bump or a feature flag, or the VFS
opens but a row does not survive a worker reload in both browsers served
with the headers. Taking it is a plan correction written to `40-log.md`
with what was tried, an edit to this section, and an escalation in
`50-result.md`, because it is a second storage backend and ADR-0038 r5's
wording ("sqlite-wasm-rs with OPFS") is then the maintainer's to revise.

## The facade

`keepclone-core` exposes what F096 needs and nothing more: `Storage`
(`open(location)`, `migrate`, `schema_version`, `meta_get`/`meta_set`,
`close`, `vfs_name`; on wasm `install_web_storage().await` first),
`unlock(material_json, secret) -> keyring_json`, `stretch_passphrase`
for the timed check, a version string — and (corrected in Phase B) the
`aead-1` primitives one by one, `derive_from_high_entropy`,
`hkdf_sha256`, `seal`, `seal_with_nonce`, `open`, `new_identity_key_pair`,
`public_key_of`, `settings_id`, with bytes as slices: the vectors have to
pass through both bindings and a binding sees only the facade. No document, no sync, no ports, no `reqwest`; the
five port traits are F097+'s to introduce where a caller exists.

## The bindings

- **wasm**: `core/bindings/wasm`, `crate-type = ["cdylib"]`,
  `wasm-bindgen` over the facade, built by `wasm-pack build --release
  --target web` into `pkg/` (ignored). Beside it `check/`: `worker.js`
  (a module worker: init, open on OPFS, migrate, bump a counter row,
  run the vectors, time the settled-cost unlock, post one JSON result),
  `index.html` (spawns the worker, terminates it, spawns a fresh one,
  reads the counter back, POSTs the combined result to `/result`), and
  `check.mjs` (node: serves `pkg/`, `check/` and the vectors with the
  `add_header` lines **parsed from `frontend/nginx.conf`** rather than
  copied, launches the browser headless on a throwaway profile, waits
  for the POST, prints it as YAML, exits 0 only when every field
  passed). No Playwright as a driver: stock Firefox cannot be driven by
  it, and `firefox --headless <url>` plus `chrome --headless=new
  --user-data-dir=<tmp> <url>` need no driver. Playwright is used for
  one thing, fetching a Chromium binary, and the script takes
  `--browser firefox|chromium [--executable <path>]`.
- **Flutter**: `core/bindings/flutter`, `crate-type = ["cdylib",
  "staticlib"]`, `flutter_rust_bridge` 2.13.0 exactly; `src/api.rs` is
  the frb input over the facade; `frb_generated.rs` committed. The Dart
  package `frontend/packages/keepclone_core/` is created with
  `fvm flutter create --template=package`, gets `flutter_rust_bridge:
  2.13.0` (exact), `flutter_rust_bridge.yaml` with `rust_root:
  ../../../core/bindings/flutter`, `rust_input: crate::api`,
  `dart_output: lib/src/rust`, and the generated Dart committed. Its one
  test opens the host library through `ExternalLibrary.open`, path
  `../../../core/target/debug/libkeepclone_flutter.so` unless
  `KEEPCLONE_CORE_LIB` says otherwise, and runs every vector file
  through the bridge. The platform build glue (cargokit, `android/`,
  `ios/`) is F100's; this package is a Dart package with a native test,
  not yet a plugin. If `fvm` does not find `frontend/.fvmrc` from the
  package directory, symlink it there; never a second copy (ADR-0010).

Rejected: generated code ignored and rebuilt like `frontend/lib/_gen/`
— `cargo test` would then need the generator installed, and the pin
lives in the generated headers. Rejected: the Dart package under
`core/` — `fvm` may run only inside `frontend/`.

## Pins

```yaml
core/rust-toolchain.toml:  channel "1.98.1", targets [wasm32-unknown-unknown],
                           components [rustfmt, clippy]
core/Cargo.lock:           every crate, wasm-bindgen among them; committed
wasm-pack:                 0.15.0, installed outside the repo; the toolbox
                           row states the version and the install line;
                           wasm-pack fetches the wasm-bindgen CLI matching
                           Cargo.lock
flutter_rust_bridge:       2.13.0 on pub (exact) and =2.13.0 in Cargo.toml;
                           flutter_rust_bridge_codegen installed at 2.13.0
                           (--locked); frb refuses a mismatch at runtime
playwright:                only to fetch Chromium; the exact version typed
                           in the toolbox row (npx playwright@<ver> install
                           chromium) and the Chromium build it fetched in
                           the result
cargo-ndk:                 F100
```

## Registry and docs

A third `registries:` block in `doc/architecture/slices/schema.yml`:

```yaml
core:
  directory: core/doc/slices/
  source_roots: [core/crates, core/bindings,
                 frontend/packages/keepclone_core/lib]
  test_roots:   [frontend/packages/keepclone_core/test]
```

Five slices: `crypto`, `storage`, `application` (the facade crate),
`bindings-flutter` (the Rust crate and the Dart package), `bindings-wasm`
(the crate, the worker glue and the check). Edges as Cargo has them,
`via` the reached crate's `src/lib.rs`; the page says the check is
Cargo's and the registry is the map. The JS and HTML under `check/` are
owned by `bindings-wasm` and, like the `.rs` files, never opened.

`core/doc/architecture.md` is an index like the other two; under
`core/doc/architecture/`: `crypto.md` (the crate against
`doc/encryption.md`, the vectors and how to regenerate them, the trap
on `p=1` restated for Rust), `storage.md` (the two backends, the VFS,
the worker rule, the getrandom trap, the fallback state), `bindings.md`
(both bindings, what is committed, the version pin trap). `core/CLAUDE.md`
carries the stack rules. Root `doc/architecture.md` and `README.md` gain
the core line beside frontend and backend; root `CLAUDE.md` gains
`core/` in its tree and the three cargo lines in Commands.

ADR-0038 `built` none → partial with a `built_note` naming what is not
built, a dated `## Revisions` entry stating the storage outcome, and
`binds` gaining `core/**` and `frontend/packages/keepclone_core/**`;
ADR-0010 `binds` gaining `core/rust-toolchain.toml`, `core/Cargo.lock`,
`frontend/packages/keepclone_core/pubspec.yaml`. The ADR index row for
0038 follows `built`. No rationale claim is edited: r5 is `logical`, and
if the fallback is taken the result escalates rather than rewrites.

# Files to Modify

New, under `core/` (all of it is new):

| Path | Why |
|---|---|
| `core/Cargo.toml`, `core/Cargo.lock` | the workspace and its pins |
| `core/rust-toolchain.toml` | ADR-0010: channel and target travel with the repo |
| `core/.cargo/config.toml` | the getrandom backend for the wasm target |
| `core/CLAUDE.md` | stack rules for the core |
| `core/crates/keepclone-crypto/**` | `aead-1` in Rust; `vectors/*.json`; tests over them |
| `core/crates/keepclone-storage/**` | `Storage`, migration 0001, both backends |
| `core/crates/keepclone-core/**` | the facade |
| `core/bindings/flutter/**` | frb crate; `api.rs`; committed `frb_generated.rs` |
| `core/bindings/wasm/**` | wasm-bindgen crate; `check/{index.html,worker.js,check.mjs}` |
| `core/doc/architecture.md`, `core/doc/architecture/*.md` | the core's pages |
| `core/doc/slices/README.md`, `core/doc/slices/<id>/{meta.yml,<id>.md}` | the third registry |

New, under `frontend/`:

| Path | Why |
|---|---|
| `frontend/packages/keepclone_core/**` | the Dart half of the bridge; committed generated Dart; the vector test |
| `frontend/test/core/crypto_vectors_test.dart` | writes the vectors once; reads them in the default suite |

Edited:

| Path | Why |
|---|---|
| `.gitignore` | `core/target/`, `core/bindings/wasm/pkg/`, `core/bindings/wasm/check/node_modules/`, the package's `.dart_tool/` |
| `doc/architecture/slices/schema.yml` | the `core` registries block |
| `doc/architecture/slices/README.md` | the third row and "two registries" → three |
| `doc/architecture.md`, `README.md`, `CLAUDE.md` | the core in the component list, the tree and Commands |
| `doc/toolbox.md` | one row per new command (list in the checklist) |
| `doc/encryption.md` | the two sentences naming Dart files as reference implementations name the Rust crate beside them; nothing else |
| `doc/adr/0038-…md`, `doc/adr/README.md` | `built`, `built_note`, Revisions, `binds`; the index row |
| `doc/adr/0010-toolchains-pinned-in-repo.md` | `binds` |
| `doc/adr/0037-web-is-a-supported-target/unlock-measurement.md` | the worker number appended under its own heading |
| `frontend/doc/slices/core/meta.yml` | only if `frontend/test/core/crypto_vectors_test.dart` is not already matched by its `owns` |

# Task Checklist

Every phase: read `40-log.md` first; append to it only what the diff
cannot say; add the toolbox row **before** a command is first run.

## Phase A — workspace, crypto, vectors, native tests

1. Add the toolbox rows for `cd core && cargo fmt --check`,
   `cd core && cargo clippy --all-targets -- -D warnings`,
   `cd core && cargo test`, and for
   `cd frontend && CRYPTO_VECTORS_WRITE=1 fvm flutter test
   test/core/crypto_vectors_test.dart` (the regeneration).
2. `core/Cargo.toml` workspace, `rust-toolchain.toml`, `.gitignore`
   entries, `core/CLAUDE.md` (commands, 80 columns, `forbid(unsafe_code)`
   in the crates, errors are types not strings, no `unwrap` outside
   tests).
3. `frontend/test/core/crypto_vectors_test.dart`: write mode and read
   mode; run it in write mode once; commit the six files; run the
   default suite and confirm it reads them green.
4. `keepclone-crypto`: the surface above; a test module per vector file
   that loads the JSON and asserts; the aad-mismatch entry asserts a
   `DecryptionFailure`; the settled-cost Argon2 entry runs in one test
   of its own, so a failure names it and the suite stays under ten
   seconds.
5. `keepclone-core` facade over the crypto crate only: `unlock`,
   `stretch_passphrase`, the version string; storage joins it in B.
6. **Handoff A**: `cargo fmt --check`, `clippy -D warnings`, `cargo test`
   green natively; the vectors committed and the Dart suite reading them
   green; log entries for anything the vectors forced on the Rust
   surface (a nonce API, an encoding).

## Phase B — wasm binding, storage on both targets, browser check, number

7. Toolbox rows for `cd core && wasm-pack build bindings/wasm --release
   --target web`, `node core/bindings/wasm/check/check.mjs --browser
   <firefox|chromium>`, and `npx playwright@<ver> install chromium`.
8. `keepclone-storage` native half over `rusqlite`, migration 0001, and
   the facade's `open`/`migrate`/`meta_get`/`meta_set`, with a test that
   opens a temp file, migrates, writes a `meta` row, reopens and reads it
   back. Then the web half over `sqlite-wasm-rs` with the OPFS SAH pool
   VFS; `core/.cargo/config.toml`; `cargo build --target
   wasm32-unknown-unknown -p keepclone-wasm` clean (or the trigger in
   the Strategy fires — then the fallback, logged).
9. `core/bindings/wasm`: wasm-bindgen over the facade; `check/`.
10. Run the check in Firefox 153; obtain Chromium with Playwright (if the
    network refuses, log it and go on with Firefox); run it there. Both
    must report: `crossOriginIsolated: true`, the VFS name, migrated to
    1, the counter row read back by a fresh worker at the old value plus
    one, every vector file passed, and `unlockMs` at the settled cost.
11. Append the worker numbers to
    `doc/adr/0037-web-is-a-supported-target/unlock-measurement.md` under
    a heading of their own: date, browser versions, the Rust
    toolchain, `unlockMs` per browser, and that the main thread was
    never held because the work is a worker's.
12. **Handoff B**: the wasm build command and the check script exit 0 in
    each browser run, the YAML output pasted into the log, the number in
    the detail file; if the fallback was taken, the log says what
    failed and the Strategy section is edited.

## Phase C — Flutter bridge package and Dart test

13. Toolbox rows for `cargo install flutter_rust_bridge_codegen
    --version 2.13.0 --locked`, `cd frontend/packages/keepclone_core &&
    flutter_rust_bridge_codegen generate`, `cd core && cargo build -p
    keepclone-flutter`, and `cd frontend/packages/keepclone_core && fvm
    flutter test` (its block also carries `fvm flutter analyze` and
    `fvm dart format .` for the package).
14. `core/bindings/flutter` crate and `api.rs`; the Dart package;
    generate; commit both generated halves.
15. `test/crypto_vectors_test.dart` in the package: opens the host `.so`,
    runs every vector file through the bridge, unlocks the keyring
    vector.
16. **Handoff C**: `cargo build -p keepclone-flutter` then the package's
    `fvm flutter test` green; regenerating produces no diff; `cargo
    clippy --all-targets -D warnings` still clean with the new crate.

## Phase D — docs, registry, toolbox, ADR, result

17. `core/doc/slices/` and the schema block; `core/doc/architecture.md`
    and its three pages, traps in the format
    `doc/architecture/traps/schema.yml` gives (getrandom on wasm; `p=1`;
    the frb version must match on both sides; the VFS exists only in a
    worker).
18. Root `doc/architecture.md`, `README.md`, `CLAUDE.md`,
    `doc/architecture/slices/README.md`, `doc/encryption.md` sentences.
19. ADR-0038 `built`/`built_note`/Revisions/`binds`, ADR-0010 `binds`,
    `doc/adr/README.md` row.
20. Re-read every toolbox row against the command as it ended up being
    typed; `cairn arch check`, `cairn adr check`, `roady task check`.
21. `50-result.md` with the proposed commit message (`feat(frontend):`
    … `Closes F096`), the browser YAML for each browser, Safari
    recorded as not run, the escalations (fallback taken or not,
    Chromium fetched or not, anything the maintainer's veto list
    changes), and F097's first step (the facade grows a document).

# Boundaries

- **`frontend/lib/**` is not edited.** The Dart client is the
  specification (ADR-0038 r7) and stays as it is until F100; the vector
  writer is a test, and it reads the Dart crypto through its public
  surface only. In particular `crypto_suite.dart`, `keyring_vault.dart`,
  `record_ids.dart` keep their signatures and behaviour.
- **No crate under `frontend/lib` and no `keepclone_core` import there.**
  The package exists for its test; wiring it into the app is F100.
- **Nothing under `backend/`.** The server never sees any of this
  (ADR-0001), and no wire field changes.
- **No `reqwest`, no port traits, no document type, no sync** in the
  workspace. F097 adds the document, F098 the wire; a trait with one
  caller that is a test is a guess.
- **No vector for the record or blob envelope**, and no envelope code in
  the crypto crate. Those are wire formats (F098) and `doc/encryption.md`
  keeps naming `sync_codec.dart` and `blob_envelope.dart` as their
  reference.
- **The Argon2id parameters are read from the wrap, never compiled in**,
  and `p` is whatever the wrap says; the crate refuses nothing about `p`
  (`doc/encryption.md`: the pin is the Dart writer's, and F096 writes no
  wrap the Dart client has to open).
- **No second Argon2 and no second AEAD implementation**: RustCrypto
  only, no `js-sys`/WebCrypto shim on wasm for any primitive.
- **ADR rationale claims are not edited.** `built`, `built_note`,
  Revisions and `binds` are; r5's wording is the maintainer's if the
  fallback is taken.
- **`frontend/nginx.conf` and `frontend/Dockerfile` are not edited**; the
  check parses the former and never carries its own copy of the header
  values.
- **The shared stack on `:8080`/`:9090` is not touched**; the check
  serves itself.
- **`doc/areas.yml`, `doc/prototype.md`, the design note** are not
  edited (design note `still_open` names the first two as the
  maintainer's; a design note records what was thought on its date).
- **`frontend/lib/_gen/` conventions are not changed**; the committed
  generated code is the package's and the frb crate's only.

# Definition of done

```sh
# the core, natively
cd core && cargo fmt --check                                 # no diff
cd core && cargo clippy --all-targets -- -D warnings         # clean
cd core && cargo test                                        # all green

# the core, in a browser worker (each exits 0)
cd core && wasm-pack build bindings/wasm --release --target web
node core/bindings/wasm/check/check.mjs --browser firefox
node core/bindings/wasm/check/check.mjs --browser chromium   # or the log
                                                             # says why not
# the bridge
cd core && cargo build -p keepclone-flutter
cd frontend/packages/keepclone_core && fvm flutter analyze   # no issues
cd frontend/packages/keepclone_core && fvm flutter test      # green
cd frontend/packages/keepclone_core \
  && md5sum ../../../core/bindings/flutter/src/frb_generated.rs \
       lib/src/rust/*.dart > /tmp/frb.md5 \
  && flutter_rust_bridge_codegen generate && md5sum -c /tmp/frb.md5
                                            # every line OK: regenerating
                                            # changed nothing (corrected in
                                            # Phase C: git status cannot see
                                            # a change inside an untracked
                                            # path, and every path here is
                                            # new until the task lands)

# the Dart reference still produces the committed vectors
cd frontend && fvm flutter test test/core/crypto_vectors_test.dart
cd frontend && fvm flutter analyze                           # no issues

# the records
cairn arch check                                             # no findings
cairn adr check                                              # no findings
roady task check                                             # no findings

# narrow lines about this change
ls core/crates/keepclone-crypto/vectors/*.json | wc -l       # 6
grep -rn "keepclone_core" frontend/lib                       # nothing
grep -rln "reqwest\|trait SecureStore\|trait Http" core/     # nothing
grep -rn "getrandom_backend" core/.cargo/config.toml         # one line
grep -n '^channel = "1.98.1"' core/rust-toolchain.toml       # one line
grep -c 'flutter_rust_bridge.*2\.12\.0' \
  core/bindings/flutter/Cargo.toml \
  frontend/packages/keepclone_core/pubspec.yaml              # 1 each
grep -n 'add_header' core/bindings/wasm/check/check.mjs      # parses, no
                                                             # header value
grep -n 'same-origin\|require-corp' core/bindings/wasm/check/check.mjs
                                                             # nothing
grep -n 'F096\|worker' \
  doc/adr/0037-web-is-a-supported-target/unlock-measurement.md  # present
grep -n '^built: partial' doc/adr/0038-*.md                  # one line
grep -n 'core/doc/slices' doc/architecture/slices/schema.yml # one line
# every cargo / wasm-pack / npx / node / codegen command in this plan has
# a toolbox heading:
for c in 'cargo fmt --check' 'cargo clippy' 'cargo test' \
  'wasm-pack build' 'check.mjs' 'playwright' \
  'flutter_rust_bridge_codegen' 'cargo build -p keepclone-flutter' \
  'packages/keepclone_core && fvm flutter test' \
  'CRYPTO_VECTORS_WRITE'; do
  grep -q "^### .*$c" doc/toolbox.md || echo "no row: $c"; done  # silent
```

# Risks

- **`sqlite-wasm-rs` does not build or its VFS does not persist.** Shown
  by step 8 or by the check's counter not surviving the worker reload.
  The fallback and its trigger are in the Strategy; taking it is an
  escalation, not a failure of the task.
- **`getrandom` on `wasm32-unknown-unknown`.** Shown by a compile error
  naming the crate's backend. Fixed in `.cargo/config.toml`; a trap on
  `storage.md`.
- **Argon2id at 64 MiB in wasm is slow or out of memory.** Shown by
  `unlockMs` far above 3 s or the worker dying. The memory is under the
  wasm heap's default maximum; a number well above the main-thread figure
  reopens nothing in an ADR (r6 and r7 of ADR-0037 are superseded) but is
  reported beside it as it is.
- **The vectors expose a difference between the Dart client and the
  specification.** `deriveFromHighEntropy` uses no salt and
  `KeyringVault` a fixed info string; `hkdf.dart` defaults the salt to
  zeros. Where Rust must match Dart against the spec's wording, Dart
  wins (it is the reference) and `doc/encryption.md` is corrected in the
  same pass, as a logged finding.
- **Playwright cannot fetch Chromium** (no network). Shown by the install
  failing. Firefox alone, logged and escalated; the acceptance criterion
  says both browsers and the result says which ran.
- **Stock Firefox headless does not run module workers or OPFS the way
  the check expects.** Shown by the check timing out without a POST. The
  page reports partial results on `error` events, so the YAML says which
  step died rather than nothing.
- **`cairn arch check` over a registry whose source roots hold `.rs`,
  `.js` and `.html`.** Owned and not opened is what the schema says;
  a `via` naming a Rust path is a glob that must match a file, which
  `src/lib.rs` does. A notice for an unused `via` is expected and is not
  a failure.
- **`fvm` from `frontend/packages/keepclone_core/` does not see
  `frontend/.fvmrc`.** Shown by fvm asking to pin. A symlink to the one
  file, never a copy.
- **rustup has to download the `1.98.1` named toolchain** even though
  `stable` is 1.98.1 today. Shown by the first `cargo` call in `core/`.
  Needs the network once; if refused, escalate rather than pin `stable`.
- **A rewrite of the vectors is not a no-op diff** (a nonce, a keypair
  Dart draws). The vector records what Dart drew and Rust opens or
  re-derives it; `seal_with_nonce` is what makes Rust's own seal
  comparable. Regenerate only when the Dart reference changes, and say
  so in the log.
- **Phase handoffs drift**: an agent starting Phase C without B's
  facade surface. Each handoff line states what compiles and what test
  passes; the next phase begins by running its predecessor's handoff.
