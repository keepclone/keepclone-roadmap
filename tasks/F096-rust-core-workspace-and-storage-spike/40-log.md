# Log

## Baseline, before the first edit (branch `feat/F096-rust-core` off `main` ebb84dc)

Only the gate lines Phase A can move were run; the rest name files that
do not exist yet and were left for their phases.

```text
cd core && cargo fmt --check             core/ does not exist; exit 1
ls core/crates/keepclone-crypto/vectors  none
grep -rn keepclone_core frontend/lib     nothing (exit 1), as expected
grep reqwest|trait SecureStore|Http core nothing (no core/)
toolbox loop                             all ten "no row", as expected
cd frontend && fvm flutter analyze       6 errors, all in lib/_gen-dependent
                                         files (stale generated code in this
                                         worktree); after
                                         `fvm dart run build_runner build`:
                                         No issues found
cairn arch check                         no findings
```

Toolchains: rustup had `stable` (1.98.1) and `1.98.0` as named toolchains
but **not** `1.98.1` by name; the first `rustup … --toolchain 1.98.1`
call auto-installed it (network was available). The wasm32 target for
that named toolchain is installed by `rust-toolchain.toml` on the first
cargo call in `core/`. Crate versions resolving today match the plan's
list, plus `getrandom 0.4`, `base64 0.23`, `zeroize 1.9`, `thiserror 2`.

## Plan correction: the regeneration gate line ran git from the wrong directory

The Definition of done line `cd frontend/packages/keepclone_core &&
flutter_rust_bridge_codegen generate && git status --porcelain
core/bindings/flutter frontend/packages` named both paths from the repo
root after a `cd` three levels down, so git would have found neither.
Corrected in `30-plan.md` to `git -C ../../.. status --porcelain …`,
which is the same check with its paths resolvable. A fact correction, not
a change of shape.

## What the vectors forced on the Rust surface

- **`seal_with_nonce` beside `seal`.** Dart draws its nonce inside
  `seal` and the vector records it, so the only way to compare
  ciphertext byte for byte is a seal that takes the nonce. Named so the
  danger reads at the call site; `seal` is what production code uses.
- **HKDF returns a `Result`.** The `hkdf` crate's `expand` fails past
  255 blocks, and the workspace denies `unwrap`/`expect`, so
  `derive_from_high_entropy` and `record_ids::settings_id` are
  `Result<_, KdfFailure>` although a 32- or 16-byte output cannot fail.
  Type honesty over ergonomics; the facade flattens it to a string.
- **`vault::with_passphrase` takes the cost.** Dart's hard-codes the
  settled cost; the Boundaries say parameters are never compiled in, so
  the Rust caller passes one. There is no `SETTLED_COST` constant in the
  crate. Whoever wires the passphrase screen (F100) chooses it there.
- **Decoding is padding-indifferent.** Dart decodes through
  `base64Url.normalize`, so a padded field opens on Dart; Rust's engine
  is configured `DecodePaddingMode::Indifferent` to match, and encodes
  without padding as the wire does.
- **A cheap-cost keyring wrap has no Dart API.** `KeyringVault.
  withPassphrase` only writes the settled cost, so the Dart test builds
  the cheap wrap from the same public pieces (`stretchPassphrase`,
  `seal`, `KeyringWrap`, `KeyMaterial`) — still the public surface, no
  `frontend/lib` edit.
- **The recovery code vector carries the code as a person types it**
  (`recovery_code_as_typed`: lower case, `O` for zero, `l` for one,
  spaces), so normalisation is part of what the vector checks on both
  sides, not only generation.
- **The AEAD vector has `open_aad` and `opens` fields** rather than a
  separate mismatch file: one entry sealed under one record id and
  opened under another must fail; every other entry has
  `open_aad == aad`.

## Dead ends, briefly

- `chacha20poly1305 0.11` deprecates `XNonce::from_slice`; a
  `&XNonce::from([u8; 24])` is what it wants.
- Integration-test binaries each compile `tests/support/mod.rs` and use
  a subset, so `-D warnings` fails on dead code; the module carries an
  `#![allow(dead_code)]` with the reason. Test-only.
- Not a dead end but worth knowing: the settled-cost Argon2 in a debug
  `cargo test` takes ~1.4 s per call, and `keyring_wrap.rs` pays it
  twice (the recovery secret is tried against the passphrase wrap
  first, as Dart does). The whole suite is under 3 s.

## Escalations

None. No line in the plan contradicted another for Phase A, and the
one defect found was a fact correction (above).

## Handoff after Phase A

```yaml
branch: feat/F096-rust-core   # off main ebb84dc; nothing committed or staged
compiles:
  cd core && cargo build              # workspace: keepclone-crypto, keepclone-core
  toolchain: 1.98.1 by name, wasm32-unknown-unknown target installed for it
    (rust-toolchain.toml pulled it in; no wasm build attempted yet)
green:
  cd core && cargo fmt --check
  cd core && cargo clippy --all-targets -- -D warnings
  cd core && cargo test                # 30 tests, 0 failed, < 3 s
  cd frontend && fvm flutter test test/core/crypto_vectors_test.dart   # read mode
  cd frontend && fvm flutter analyze   # no issues
  cairn arch check                     # no findings; the Dart test is owned
                                       # by frontend's `core` slice already
vectors: core/crates/keepclone-crypto/vectors/
  - argon2id.json           # entry 0 is password/somesalt at m=65536 t=2 p=1,
                            # and equals the C library's 09316115… tag
  - hkdf_sha256.json        # {rfc5869: [...], derive_from_high_entropy: [...]}
  - xchacha20poly1305.json  # fields key, nonce, plaintext, aad, open_aad, opens,
                            # ciphertext (tag appended); one entry opens: false
  - x25519.json             # private_key -> public_key
  - keyring_wrap.json       # keyring (object), recovery_code,
                            # recovery_code_as_typed, passphrase,
                            # material (object); names "the settled cost",
                            # "the cheap cost" (m=1024 t=1 p=1)
  - record_ids.json         # id_key -> settings
  regenerate: cd frontend && CRYPTO_VECTORS_WRITE=1 fvm flutter test
              test/core/crypto_vectors_test.dart   # never a no-op diff
crates:
  keepclone-crypto:
    modules: aead (seal, seal_with_nonce, open, Sealed), kdf
      (stretch_passphrase, derive_from_high_entropy, hkdf_sha256,
      PassphraseCost{memory_kib,iterations,parallelism} serde m/t/p),
      identity (new_identity_key_pair, public_key_of), keyring (Keyring,
      Epoch, KeyMaterial, KeyringWrap, WrapMethod; encode/decode JSON),
      vault (create, material_for, unlock, with_passphrase(cost),
      without_passphrase), record_ids (settings_id), recovery_code
      (generate, normalize), encoding (base64url), random (getrandom)
    errors: DecryptionFailure, SealFailure, RandomFailure, KdfFailure,
      FormatError, UnlockFailure; vault::WrapFailure; aead::SealError
    KeyBytes = Zeroizing<[u8; 32]>; Keyring/Epoch are ZeroizeOnDrop
  keepclone-core (facade, strings in and out):
    version() -> &str
    unlock(material_json, secret) -> Result<keyring_json, UnlockError
      {WrongSecret, Format(String), Cost(String)}>
    stretch_passphrase(passphrase, salt, m, t, p) -> Result<Vec<u8>, StretchError>
toolbox rows added: cargo fmt --check, cargo clippy, cargo test,
  CRYPTO_VECTORS_WRITE (all under "Is the code still good?"); the loop
  in the gate still reports the six Phase B/C rows as missing, as it must
next phase must know:
  - getrandom is 0.4 (plan said "its JavaScript backend"): the wasm
    feature is `wasm_js` and the cfg is `getrandom_backend="wasm_js"`;
    crates/keepclone-crypto/src/random.rs is where a wasm build that
    forgot core/.cargo/config.toml fails
  - x25519-dalek 3.0 needs the `static_secrets` feature (set in the
    workspace deps); base64 0.23 keeps the 0.22 Engine API
  - `[lints]` are workspace-level: unsafe forbidden, unwrap/expect denied;
    a new crate needs `[lints] workspace = true`
  - keepclone-core's tests read ../keepclone-crypto/vectors/ by relative
    path; a wasm check that serves the vectors serves that directory
  - frontend/lib/_gen was stale in this worktree; build_runner was run
    (ignored output, no diff)
```

## Phase B baseline (before the first Phase B edit)

```text
cd core && wasm-pack build bindings/wasm …    no Cargo.toml under bindings/wasm; exit 1
node core/bindings/wasm/check/check.mjs …     module not found; exit 1
cd core && cargo build --target wasm32-unknown-unknown -p keepclone-core
                                              fails in getrandom 0.4.3 exactly as
                                              the plan predicted ("wasm_js" feature)
cairn arch check                              no findings
```

## Plan corrections (Phase B)

- **`rusqlite` runs on wasm32 itself.** Its 0.40 default feature
  `ffi-sqlite-wasm-rs` swaps `libsqlite3-sys` for `sqlite-wasm-rs` on
  `wasm32-unknown-unknown`, so the storage crate is `rusqlite` on both
  targets and only the feature set (`bundled` natively) and the VFS
  install (`web.rs`) are target-gated. The plan's "rusqlite natively,
  sqlite-wasm-rs on wasm" as two backends was false — and raw
  `sqlite-wasm-rs` is `unsafe` FFI, which the workspace forbids anyway.
  Strategy §Storage corrected.
- **The VFS is not in `sqlite-wasm-rs` 0.5.5.** `sahpool` moved to the
  sibling crate `sqlite-wasm-vfs` 0.2 (over `rsqlite-vfs` 0.1); `install`
  is async and takes `rusqlite::ffi::WasmOsCallback`. Strategy corrected.
- **The facade gained the primitives** (`derive_from_high_entropy`,
  `hkdf_sha256`, `seal`, `seal_with_nonce`, `open`,
  `new_identity_key_pair`, `public_key_of`, `settings_id`): the vectors
  have to pass through both bindings and a binding sees only the facade.
  Strategy §The facade corrected; Phase C drives the same surface.
- **Step 8's `cargo build --target wasm32-unknown-unknown -p
  keepclone-wasm`** has no heading of its own; it and the wasm-target
  clippy line are invocations in the `wasm-pack build` row's block, the
  row being the question they answer faster.

## Dead ends and traps found

- **A system clang is a prerequisite the pins cannot carry.**
  `sqlite-wasm-rs` compiles SQLite and a musl shim with `cc`; the shim
  uses C23 `[[noreturn]]`, which Ubuntu's clang 14 refuses in its
  default `gnu17` mode. `-std=c2x` gets past that and then loses musl's
  `off_t` (strict ISO defines `__STRICT_ANSI__`, so musl's `features.h`
  defines no `_BSD_SOURCE`). `-std=gnu2x` builds. Set as
  `CFLAGS_wasm32_unknown_unknown` under `[env]` in
  `core/.cargo/config.toml`, scoped to the target — a compiler flag, so
  not the fallback trigger. Phase D: a trap on `storage.md`; the toolbox
  row already says it.
- **`forbid(unsafe_code)` and wasm-bindgen coexist**: the macro's
  `unsafe` is in an external-macro span and the lint does not fire. No
  per-crate lint override was needed.
- **The check's first Firefox run had no `unlockMs`**: the worker looked
  for the settled cost at `wrap.cost.m`; `KeyMaterial` carries it at
  `wrap.kdf.m` beside `alg`. Fixed in `worker.js`.
- **Firefox 153 headless on a fresh profile** ran a module worker and
  OPFS with no pref set; the `user.js` the script writes only silences
  first-run pages. Chromium was launched with `--no-sandbox` from the
  start and was not tried without it.
- **Argon2id at 64 MiB in wasm is fast**, not slow: 108 ms (Chromium) /
  135 ms (Firefox) against the 3.1 s ADR-0037 recorded for the Dart→JS
  build on the main thread. The gap is the implementation
  (RustCrypto → wasm, `wasm-opt`), not only the thread; the detail file
  says so. `stretchMs` sits 30–40 ms above `unlockMs` because it is the
  worker's first 64 MiB allocation.
- `node:fs`'s `globSync` prints an experimental warning on Node 22;
  the script scans `~/.cache/ms-playwright` with `readdirSync` instead.

## Browser results

Firefox 153.0.4 (`/usr/bin/firefox`), `node check.mjs --browser firefox`, exit 0:

```yaml
browser: "firefox"
executable: "firefox"
browserVersion: "Mozilla Firefox 153.0.4"
headersSent:
  Cross-Origin-Opener-Policy: "same-origin"
  Cross-Origin-Embedder-Policy: "require-corp"
  Cache-Control: "no-cache"
timedOut: false
browserExitedEarly: null
result:
  page:
    crossOriginIsolated: true
    userAgent: "Mozilla/5.0 (X11; Linux x86_64; rv:153.0) Gecko/20100101 Firefox/153.0"
  first:
    ok: true
    report:
      mode: "full"
      steps:
        - "init"
        - "open"
        - "migrate"
        - "counter"
        - "vectors argon2id.json"
        - "vectors hkdf_sha256.json"
        - "vectors xchacha20poly1305.json"
        - "vectors x25519.json"
        - "vectors record_ids.json"
        - "vectors keyring_wrap.json"
      version: "0.1.0"
      crossOriginIsolated: true
      vfs: "opfs-sahpool"
      migratedTo: 1
      counterBefore: null
      counterAfter: 1
      opfsEntries:
        - ".opfs-sahpool"
      vectors:
        argon2id.json: "passed"
        hkdf_sha256.json: "passed"
        xchacha20poly1305.json: "passed"
        x25519.json: "passed"
        record_ids.json: "passed"
        keyring_wrap.json: "passed"
      stretchMs: 173
      unlockMs: 135
      unlockWithRecoveryCodeMs: 138
  second:
    ok: true
    report:
      mode: "storage"
      steps:
        - "init"
        - "open"
        - "migrate"
        - "counter"
      version: "0.1.0"
      crossOriginIsolated: true
      vfs: "opfs-sahpool"
      migratedTo: 1
      counterBefore: 1
      counterAfter: 2
      opfsEntries:
        - ".opfs-sahpool"
verdict:
  pageIsolated: true
  workerIsolated: true
  bothWorkersFinished: true
  onOpfsVfs: true
  migratedToOne: true
  rowSurvivedWorkerReload: true
  everyVectorFilePassed: true
  unlockTimed: true
passed: true
```

Chromium — Chrome for Testing 153.0.8010.12, Playwright build 1243
(what `playwright@1.63.0` names; it was already under
`~/.cache/ms-playwright` when Phase B started, so the toolbox's install
line was not run again), `node check.mjs --browser chromium`, exit 0:

```yaml
browser: "chromium"
executable: "~/.cache/ms-playwright/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell"
browserVersion: "Google Chrome for Testing 153.0.8010.12"
headersSent:
  Cross-Origin-Opener-Policy: "same-origin"
  Cross-Origin-Embedder-Policy: "require-corp"
  Cache-Control: "no-cache"
timedOut: false
browserExitedEarly: null
result:
  page:
    crossOriginIsolated: true
    userAgent: "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) HeadlessChrome/153.0.8010.12 Safari/537.36"
  first:
    ok: true
    report:
      mode: "full"
      steps:
        - "init"
        - "open"
        - "migrate"
        - "counter"
        - "vectors argon2id.json"
        - "vectors hkdf_sha256.json"
        - "vectors xchacha20poly1305.json"
        - "vectors x25519.json"
        - "vectors record_ids.json"
        - "vectors keyring_wrap.json"
      version: "0.1.0"
      crossOriginIsolated: true
      vfs: "opfs-sahpool"
      migratedTo: 1
      counterBefore: null
      counterAfter: 1
      opfsEntries:
        - ".opfs-sahpool"
      vectors:
        argon2id.json: "passed"
        hkdf_sha256.json: "passed"
        xchacha20poly1305.json: "passed"
        x25519.json: "passed"
        record_ids.json: "passed"
        keyring_wrap.json: "passed"
      stretchMs: 140
      unlockMs: 108
      unlockWithRecoveryCodeMs: 111
  second:
    ok: true
    report:
      mode: "storage"
      steps:
        - "init"
        - "open"
        - "migrate"
        - "counter"
      version: "0.1.0"
      crossOriginIsolated: true
      vfs: "opfs-sahpool"
      migratedTo: 1
      counterBefore: 1
      counterAfter: 2
      opfsEntries:
        - ".opfs-sahpool"
verdict:
  pageIsolated: true
  workerIsolated: true
  bothWorkersFinished: true
  onOpfsVfs: true
  migratedToOne: true
  rowSurvivedWorkerReload: true
  everyVectorFilePassed: true
  unlockTimed: true
passed: true
```

Safari: not run, as F090 recorded it.

## Escalations (Phase B)

None that stopped the phase. For the maintainer at review:

- **The fallback was not taken.** `sqlite-wasm-rs` builds and a row
  survives a worker reload in both browsers; ADR-0038 r5's wording stands.
- **A machine prerequisite outside the pins**: a clang ≥ 14 with the
  wasm32 backend, for the C in `sqlite-wasm-rs`. ADR-0010 pins the Rust
  toolchain and `wasm-pack`'s version, and neither carries a C compiler.
  The toolbox row states it; whether it deserves an ADR-0010 revision is
  the maintainer's.
- **The measured number is 20–30× below ADR-0037's**, for the reason the
  detail file gives (a different implementation, not only a different
  thread). Nothing in an ADR is edited; the number sits beside the old one.

## Handoff after Phase B

```yaml
branch: feat/F096-rust-core   # nothing committed or staged
compiles:
  cd core && cargo build                                        # 4 crates
  cd core && cargo build --target wasm32-unknown-unknown -p keepclone-wasm
  cd core && wasm-pack build bindings/wasm --release --target web
                                        # pkg/ (ignored): keepclone_wasm.js,
                                        # keepclone_wasm_bg.wasm 1.77 MB
green:
  cd core && cargo fmt --check
  cd core && cargo clippy --all-targets -- -D warnings
  cd core && cargo clippy --target wasm32-unknown-unknown -p keepclone-wasm -- -D warnings
  cd core && cargo test                 # 46 tests, 0 failed, < 4 s
  node core/bindings/wasm/check/check.mjs --browser firefox    # exit 0
  node core/bindings/wasm/check/check.mjs --browser chromium   # exit 0
  cairn arch check                      # no findings (core still outside
                                        # every registry; Phase D adds it)
  narrow gate lines: add_header parsed / no header literal / one
    getrandom_backend line / no reqwest or port trait; the toolbox loop
    reports only the three Phase C rows as missing
number: doc/adr/0037-web-is-a-supported-target/unlock-measurement.md,
  heading "The same unlock in a Rust worker, measured"
crates:
  keepclone-storage:
    Storage: open(location) -> Result<Storage, StorageError>   # sync on both targets
             vfs_name() -> &'static str   # "unix"/"win32" natively, "opfs-sahpool" on wasm
             migrate(&mut) -> Result<u32>  schema_version(&) -> Result<u32>
             get(&, key) -> Result<Option<String>>  set(&mut, key, value)  close(self)
    LATEST_VERSION = 1   # migration 0001: meta(key TEXT PRIMARY KEY, value TEXT NOT NULL)
    StorageError: Sqlite(rusqlite::Error) | SchemaAhead{found: i64, known: u32}
                  | VfsNotInstalled | Vfs(String)
    web (wasm only): install_vfs().await, once per worker, before open
  keepclone-core (facade; a binding sees only this):
    version() -> &str
    unlock(material_json, secret) -> Result<String, UnlockError{WrongSecret, Format(String), Cost(String)}>
    stretch_passphrase(passphrase, salt: &[u8], m, t, p) -> Result<Vec<u8>, StretchError>
    derive_from_high_entropy(secret: &str, info: &str) -> Result<Vec<u8>, CryptoError>
    hkdf_sha256(ikm: &[u8], salt: Option<&[u8]>, info: &[u8], length: usize) -> Result<Vec<u8>, CryptoError>
    seal(key, plaintext, aad: &[u8]) -> Result<Sealed{nonce: Vec<u8>, ciphertext: Vec<u8>}, CryptoError>
    seal_with_nonce(key, nonce, plaintext, aad) -> Result<Sealed, CryptoError>
    open(key, nonce, ciphertext, aad) -> Result<Vec<u8>, CryptoError>
    new_identity_key_pair() -> Result<IdentityKeyPair{private_key, public_key: Vec<u8>}, CryptoError>
    public_key_of(private_key: &[u8]) -> Result<Vec<u8>, CryptoError>
    settings_id(id_key: &[u8]) -> Result<String, CryptoError>
    CryptoError: WrongLength{field, expected, actual} | Kdf(String) | Random
                 | PlaintextTooLong | DecryptionFailure
    Storage: newtype over keepclone_storage::Storage — open, vfs_name, migrate,
             schema_version, meta_get, meta_set, close
    StorageError: Database(String) | SchemaAhead{found, known} | VfsNotInstalled | Vfs(String)
    install_web_storage().await   # cfg(wasm32) ONLY — an frb api module
                                  # must not reference it
  keepclone-wasm (bindings/wasm): the facade function for function, camelCase js_name,
    bytes as Uint8Array, errors as JsError; openStorage(location) is async and
    installs the VFS itself; Storage.vfsName() static; close(self) consumes the handle
next phase must know:
  - core/Cargo.toml members are ["crates/*", "bindings/*"]: bindings/flutter is
    picked up by the glob; give it `[lints] workspace = true`
  - cargo clippy --all-targets compiles every binding crate natively too, so
    the flutter crate's api.rs must compile on the host (it does the native
    Storage path; install_web_storage does not exist there)
  - hkdf_sha256 takes Option<&[u8]>; the wasm binding adapted it to
    Option<Vec<u8>>, and frb will want the same or Option<Vec<u8>> in api.rs
  - the facade's Storage::open is synchronous on the host; the Dart test can
    open a temp file path directly, migrate, meta_set, close, reopen
  - vectors: core/crates/keepclone-crypto/vectors/*.json; the facade's
    tests/primitives.rs shows each file's field names and how it is judged
  - keyring_wrap.json: the settled cost sits at material.wraps[].kdf.m
  - the check's JS (worker.js) is the reference for how each vector file is
    driven through a binding, including the aad-mismatch entry (opens: false)
    and the wrong-secret refusal
```

## Phase C baseline (before the first Phase C edit)

```text
cd core && cargo build -p keepclone-flutter      no such package; exit 101
ls frontend/packages                             does not exist
toolbox loop                                     "no row" for exactly the three
                                                 Phase C headings
cd frontend && fvm flutter --version             3.32.0 through frontend/.fvmrc
flutter_rust_bridge_codegen --version            2.13.0, already installed
cairn arch check                                 no findings
```

## Escalation (Phase C): the frb pin and the Flutter pin cannot both hold

`flutter_rust_bridge` 2.13.0 — the plan's pin, "pub.dev latest stable"
— needs Dart SDK `>=3.9.2` on the Dart side (every 2.13.0-beta and 2.14
beta too), and Flutter 3.32.0, which `frontend/.fvmrc` pins under
ADR-0010, ships Dart 3.8.0. `fvm flutter pub add flutter_rust_bridge:2.13.0`
refuses to resolve. Two pins the maintainer set cannot both be honoured,
which is a preparation defect, and the maintainer was not reachable.

Taken: **2.12.0 on all three sides** (generator, crate, pub package), the
newest release whose Dart package resolves on Dart 3.8 (published
2026-03-29; the 2.12.0 crate and codegen are on crates.io). What the plan
wanted — one exact version everywhere, refused at runtime on a mismatch —
holds at the other number, and the alternative, bumping Flutter, moves
the whole client's toolchain in a task that must not edit `frontend/lib`.
Corrected in `30-plan.md` (Analysis, Strategy §The bindings, §Pins, step
13, the gate's `grep -c` line) and in the toolbox rows. `cargo install
flutter_rust_bridge_codegen --version 2.12.0 --locked` replaced the
2.13.0 binary under `~/.cargo/bin`, since cargo keeps one per name. The
maintainer may prefer the Flutter bump instead; then the three pins move
together and the generated code is regenerated, nothing else changes.

## Plan corrections (Phase C)

- **The frb pin is 2.12.0**, not 2.13.0 — the escalation above; every
  place the plan named the number is corrected.
- **The regeneration gate line could not fail.** `git status
  --porcelain` prints `??` for a new directory and nothing about what
  changed inside it, and every path the line names is new until the task
  lands, so it printed 0 before and after any regeneration. The gate now
  hashes `frb_generated.rs` and `lib/src/rust/*.dart` before regenerating
  and checks them after (`md5sum -c`); the toolbox row keeps the git form,
  which is the right one once the files are tracked.
- **`[lints] workspace = true` is not possible for the frb crate.** The
  generated wire code has `#[unsafe(no_mangle)]` and `unsafe {}` blocks,
  and a workspace `forbid(unsafe_code)` cannot be allowed back for one
  module. The crate carries its own `[lints]` table — `unsafe_code =
  "deny"`, `unwrap_used`/`expect_used` denied, the same rule for every
  hand-written line — and `lib.rs` puts `#[allow(unsafe_code,
  clippy::unwrap_used, clippy::expect_used)]` on `mod frb_generated;`
  alone. Plus `unexpected_cfgs` with `check-cfg = ['cfg(frb_expand)']`,
  or `-D warnings` fails on the `frb` macro's cfg probe.
- **The frb pin lives in `core/bindings/flutter/Cargo.toml`** (not the
  workspace `[dependencies]`), because the gate greps that file and the
  crate is the only user.
- **The package's `pubspec.lock` is tracked**, as `frontend/`'s is
  (ADR-0010); the package template ignores it for a published library,
  which this is not (`publish_to: none`).

## What the generator forced on the surface

- **Errors are a struct with a plain `kind` enum and a `message`**, not
  enums with fields: frb turns an enum with data into `freezed` classes
  and refuses to generate without `freezed` in `dev_dependencies`, which
  would put `build_runner` and a second generated layer into the package.
  `UnlockError{kind: WrongSecret|Format|Cost}`, `CryptoError{kind:
  WrongLength|Kdf|Random|PlaintextTooLong|DecryptionFailure}`,
  `StorageError{kind: Database|SchemaAhead|Closed}`,
  `StretchError{message}`; each becomes a Dart class `implements
  FrbException` a caller catches and switches on `kind`.
- **`Storage` is `Mutex<Option<keepclone_core::Storage>>`** with `&self`
  methods. frb shares an opaque value between threads behind a lock that
  needs `Sync`; `rusqlite::Connection` is `Send` and not `Sync`, so the
  16 errors of the first build were all that bound. `close(&self)` takes
  the inner out; a call afterwards is `StorageErrorKind::Closed`. The
  browser-only facade variants (`VfsNotInstalled`, `Vfs`) fold into
  `Database`, since they cannot occur on this side.
- **`usize` crosses as `BigInt`** by default (`type_64bit_int` off), so
  `hkdf_sha256` takes `length: u32` and widens.
- **The generator's bare `rustfmt` sorted imports the 2015 way**, so the
  regenerated file differed from `cargo fmt`'s by three `use` lines.
  `core/rustfmt.toml` now sets `edition`/`style_edition = "2024"`; both
  write the same bytes.
- **`ExternalLibrary` is not exported by `package:flutter_rust_bridge`'s
  public entry** in 2.12.0, only by `flutter_rust_bridge_for_generated.dart`;
  the package's barrel `lib/keepclone_core.dart` re-exports it beside
  `RustLib` and the api, so a caller needs one import.
- **The generated `RustLib.kDefaultExternalLibraryLoaderConfig` points at
  `../../../core/bindings/flutter/target/release/`**, a crate-local target
  that a workspace never writes (it is `core/target/`). The test passes
  the path explicitly; F100's loader configuration has to as well.

## Dead ends, briefly

- The generator's first run in a checkout takes minutes: it runs `fvm
  install` (a no-op here, still slow) and installs `cargo-expand` for
  itself. Later runs take seconds. The toolbox row says so now.
- `flutter create --template=package` leaves `.idea/`, an `.iml`, a
  `LICENSE` reading "TODO" and a `CHANGELOG.md`; removed. `.metadata`
  kept, as `frontend/`'s is.
- `checks` 0.3.1's `throws<E>()` returns `Future<void>` and takes the
  condition as a callback; it does not return a `Subject<E>`.

## Escalations (Phase C)

The frb pin, above. Nothing else contradicted itself. For the maintainer
at review: `cargo install flutter_rust_bridge_codegen --version 2.12.0
--locked` replaced the 2.13.0 binary in `~/.cargo/bin`, and the generator
installed `cargo-expand` (unpinned, whatever resolved) beside it.

## Handoff after Phase C

```yaml
branch: feat/F096-rust-core   # nothing committed or staged
compiles:
  cd core && cargo build -p keepclone-flutter   # target/debug/libkeepclone_flutter.so
                                                # (cdylib + staticlib + rlib)
green:
  cd core && cargo fmt --check
  cd core && cargo clippy --all-targets -- -D warnings   # frb crate included
  cd core && cargo test                                  # 46 tests, 0 failed
  cd frontend/packages/keepclone_core && fvm flutter analyze   # no issues
  cd frontend/packages/keepclone_core && fvm flutter test      # 16 tests, ~12 s
                                        # (the settled-cost unlock runs 4×
                                        # through a debug build)
  regeneration: md5sum before == after on frb_generated.rs and the four
                Dart files; the git form prints 0 (untracked)
  cd frontend && fvm flutter analyze    # no issues
  cairn arch check                      # no findings (package still outside
                                        # every registry; Phase D adds it)
  narrow lines: 2.12.0 once in core/bindings/flutter/Cargo.toml and once
    in the pubspec; nothing in frontend/lib names keepclone_core; the
    toolbox loop is silent
files for Phase D (all new unless noted):
  core/rustfmt.toml                              # edited: style_edition
  core/bindings/flutter/Cargo.toml               # own [lints]; the =2.12.0 pin
  core/bindings/flutter/src/lib.rs               # mod api; allow on mod frb_generated
  core/bindings/flutter/src/api.rs               # the frb input over the facade
  core/bindings/flutter/src/frb_generated.rs     # generated, committed
  frontend/packages/keepclone_core/pubspec.yaml  # flutter_rust_bridge: 2.12.0,
                                                 # publish_to: none, dev: checks
  frontend/packages/keepclone_core/pubspec.lock  # tracked
  frontend/packages/keepclone_core/flutter_rust_bridge.yaml
  frontend/packages/keepclone_core/analysis_options.yaml   # flutter_lints, template
  frontend/packages/keepclone_core/.gitignore .metadata README.md
  frontend/packages/keepclone_core/lib/keepclone_core.dart    # barrel
  frontend/packages/keepclone_core/lib/src/rust/{api,frb_generated,
      frb_generated.io,frb_generated.web}.dart   # generated, committed
  frontend/packages/keepclone_core/test/crypto_vectors_test.dart
  doc/toolbox.md                                 # four rows, under "Is the code still good?"
for core/doc/architecture/bindings.md (traps, in the schema's format):
  - the frb version is one exact number on three sides, and the Dart
    package's SDK constraint ties it to the Flutter pin (2.13.0 needs
    Dart >=3.9.2; Flutter 3.32.0 ships 3.8.0)
  - an opaque type crossing frb must be Sync: a rusqlite Connection is
    not, hence the Mutex in api.rs
  - an enum with fields in api.rs demands freezed; errors are
    struct + kind enum
  - the generated Rust needs unsafe; the crate cannot inherit the
    workspace forbid, and lib.rs allows it on the one module
  - rustfmt style_edition must match the crates' edition or regenerating
    is never a no-op
  - the generated default loader path is not the workspace's target dir
for the registry (schema block as planned): source root
  frontend/packages/keepclone_core/lib holds generated Dart importing
  package:flutter_rust_bridge only; test root …/test
```

## Phase D baseline (before the first Phase D edit)

Every mechanical gate line re-run on the tree Phase C left, so that a
Phase D failure is Phase D's:

```text
cd core && cargo fmt --check / clippy -D warnings / test    green; 46 tests
cd core && cargo build -p keepclone-flutter                 builds
wasm-pack build … / check.mjs firefox / check.mjs chromium  exit 0 each;
                                                            unlockMs 140 / 122
                                                            (Phase B: 135 / 108)
package analyze / test / md5sum regeneration                no issues; 16 tests;
                                                            five files OK
frontend vectors test (read mode) / analyze                 6 tests; no issues
cairn arch check / cairn adr check / roady task check       no findings
narrow lines                                                all as expected;
                                                            toolbox loop silent
```

## Plan corrections (Phase D)

- **The trap format's scan roots did not include `core/doc/`.**
  `doc/architecture/traps/schema.yml` lists where a `trap:` block may
  live, `cairn arch check` reads the list, and a block anywhere else is
  reported as misplaced. Step 17 wanted traps on the core's pages, so
  the root is added there; the plan's Files table did not name the
  schema. A fact correction.
- **`doc/encryption.md` names one Dart file as the `aead-1` reference,
  not two.** Only `record_ids.dart` is named outside the two wire-format
  sentences the Boundaries keep; `crypto_suite.dart` never was. The
  record-ids sentence names the Rust file beside it, and one sentence
  under "Suite `aead-1`" says the suite is implemented once more in Rust
  and held equal by the vectors. Nothing else in the page changed.
- **`core/CLAUDE.md` said `forbid(unsafe_code)` in every crate**, which
  Phase C made false for the frb crate. Corrected there rather than left
  to the trap alone.

## Escalations (Phase D)

None new. Carried to the result for the maintainer: the frb pin against
the Flutter pin (Phase C), the clang prerequisite ADR-0010's pins cannot
carry (Phase B), and Safari not run (Phase B). ADR-0038's `binds` and
ADR-0010's `binds` were edited as the plan's step 19 says; the
description's veto list named them and the veto was not exercised.

## Review round: the maintainer decided the two open pins

Both follow-ups the result had left open were decided, and the
escalations of Phase B and Phase C that raised them are closed by this
entry:

- **The frb pin is 2.13.0, on the Flutter the maintainer bumped.**
  `frontend/.fvmrc` moved to Flutter 3.41.2 (Dart 3.11.0), which is what
  the Phase C escalation had said the alternative was. The three sides
  moved together — `cargo install flutter_rust_bridge_codegen --version
  2.13.0 --locked` (replacing the 2.12.0 binary), `=2.13.0` in
  `core/bindings/flutter/Cargo.toml` with `cargo update -p
  flutter_rust_bridge` for the lock, `fvm flutter pub add
  flutter_rust_bridge:2.13.0` in the package — and both generated halves
  were regenerated from the package directory. `api.rs` needed no edit;
  the 2.13.0 output differs from 2.12.0 in headers and one constant, and
  the regeneration gate (`md5sum -c`) holds on it. The plan's Analysis,
  §The bindings, §Pins, step 13 and the gate's `grep -c` line name
  2.13.0 again, and the toolbox row and `bindings.md` say the pin
  follows the Flutter pin rather than that it is held down by it.
- **The clang prerequisite is a machine requirement, not an ADR
  matter.** A prerequisite no pin can carry does not belong in ADR-0010;
  it is stated for a fresh checkout in one paragraph on
  `core/doc/architecture.md`, under the pins block, pointing at the trap
  on `storage.md` for the detail, and the root README's core bullet
  names it. `storage.md`'s sentence that the pins cannot travel with it
  stays, as a fact; no sentence asks for an ADR revision any more.

What the Flutter bump changed outside this task's files, left as found
(Boundaries: `frontend/lib` is not edited): `cd frontend && fvm flutter
analyze` now reports 11 `deprecated_member_use` infos (`RadioListTile`
`groupValue`/`onChanged` in `sort_order_sheet.dart` and
`choice_sheet.dart`, `hasFlag` in five test files), exit 1 where the
gate says "no issues"; `frontend/pubspec.lock` moved nine SDK-pinned
packages (`fvm flutter pub get` under the new SDK); and
`frontend/README.md` line 23 and `frontend/doc/architecture/layers.md`
line 133 still say Flutter 3.32.0. Everything else in the gate is green
on the new toolchain; the result's Tests section is the re-run.

## 2026-09-16 — the Flutter gate re-run on 3.41.9

The maintainer moved `frontend/.fvmrc` for the client's migration, which
is a change of its own. 3.47.2 and 3.44.9 were both tried and both fail
to compile `appflowy_editor` 6.2.0 (`TextInputClient.onFocusReceived`,
new in 3.44.0; the trap is on `frontend/doc/architecture/layers.md`), so
the pin settled on 3.41.9 (Dart 3.11.5), the newest release the editor
builds on. The three lines of this task's gate that run on Flutter were
re-run there, with the same outcome as on 3.41.2:

```text
cd frontend/packages/keepclone_core && fvm flutter analyze   No issues found
cd frontend/packages/keepclone_core && fvm flutter test      16 tests, all passed
cd frontend && fvm flutter test test/core/crypto_vectors_test.dart   6 tests passed
```

`libkeepclone_flutter.so` was the one already built; neither the bridge
code nor the vectors were regenerated. The result's toolchain line, its
Tests heading and its proposed commit message now say 3.41.9.
