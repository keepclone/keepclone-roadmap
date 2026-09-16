# Result: F096

## Commit

```text
feat(frontend): stand up the rust core, proven on crypto and a browser worker

One Cargo workspace both shells will consume (ADR-0038): aead-1 in Rust
against one vector set the Dart client produced, SQLite through rusqlite
on native and on wasm32, and a facade both bindings expose. The two
claims that could sink the decision hold: a database on the origin
private file system survives a worker reload in Firefox and Chromium
under the web image's headers, and the settled-cost unlock in the
worker takes about 0.1 s against the 3.1 s the main thread cost.

The storage spike found one backend where the plan expected two:
rusqlite 0.40 runs over sqlite-wasm-rs on wasm32 itself, so no unsafe
FFI is ours and the fallback ADR-0038 r5 wanted to avoid was not taken.
flutter_rust_bridge is 2.13.0 on three sides, which needs the Flutter
3.44.9 that frontend/.fvmrc now pins.

Closes F096
```

## Summary

The core exists and is checked on both targets. A reviewer deciding
where to look:

```yaml
the decision it tests:   ADR-0038 r2, r5; ADR-0020 as revised
what it proves:
  - one implementation of aead-1 passes the same six vector files
    natively (cargo test), through the Flutter binding (a Dart test on
    the host .so) and through the wasm binding (a real browser worker)
  - SQLite opens, migrates and keeps a row across a worker reload on
    OPFS, in Firefox 153.0.4 and Chromium 153.0.8010.12; Safari not run
  - the Argon2id unlock at m=64 MiB t=2 p=1 in the worker: 111-166 ms
what it does not build: the document, sync, search, the five ports,
                        either shell (F097+)
where the shape is:     core/doc/architecture.md and its three pages;
                        core/doc/slices/ is the registry
toolchain it ran on:    Rust 1.98.1, Flutter 3.44.9 (Dart 3.12.2),
                        flutter_rust_bridge 2.13.0, wasm-pack 0.15.0
```

## Changes

New under `core/` (all of it):

| Path | What it now does |
|---|---|
| `Cargo.toml`, `Cargo.lock`, `rust-toolchain.toml`, `rustfmt.toml`, `.cargo/config.toml` | the workspace, its pins (1.98.1, wasm32 target, `flutter_rust_bridge` 2.13.0 in the lock), the getrandom cfg and the clang flag for the wasm target, the 2024 style edition the generator has to match |
| `CLAUDE.md` | the stack rules: commands, layout, errors as types, no unwrap, zeroize, parameters from data |
| `crates/keepclone-crypto/` | `aead-1`: aead, kdf, identity, keyring, vault, record ids, recovery code, encoding, random; `vectors/*.json` (six files); a test module per file |
| `crates/keepclone-storage/` | `Storage` over `rusqlite` on both targets; `migrations.rs` with 0001 (`meta`); `native.rs`; `web.rs` with the OPFS pool VFS install |
| `crates/keepclone-core/` | the facade: unlock, stretch, the primitives one by one, `Storage`, `install_web_storage` (wasm32), version; tests over the vectors and a reopen |
| `bindings/wasm/` | wasm-bindgen over the facade; `check/{index.html,worker.js,check.mjs}` — the browser check, headers parsed from `frontend/nginx.conf` |
| `bindings/flutter/` | the frb crate: `api.rs` hand-written, `frb_generated.rs` committed (the 2.13.0 output), `=2.13.0` pin, own `[lints]` |
| `doc/architecture.md`, `doc/architecture/{crypto,storage,bindings}.md` | the core's pages: boundary, pins, the one machine prerequisite (clang ≥ 14 targeting wasm32, for the wasm build only), vectors, both targets, both bindings, ten traps in the schema's format |
| `doc/slices/README.md`, `doc/slices/<id>/{meta.yml,<id>.md}` | the third registry: crypto, storage, application, bindings-flutter, bindings-wasm |

New under `frontend/`:

| Path | What it now does |
|---|---|
| `packages/keepclone_core/` | the Dart half of the Flutter binding: generated `lib/src/rust/` (the 2.13.0 output), the barrel, `flutter_rust_bridge.yaml`, `pubspec.yaml` (`flutter_rust_bridge: 2.13.0`), tracked `pubspec.lock`, `test/crypto_vectors_test.dart` over the host `.so` |
| `test/core/crypto_vectors_test.dart` | writes the six vector files under `CRYPTO_VECTORS_WRITE=1`; reads and recomputes them in the default suite |

Edited:

| Path | What changed |
|---|---|
| `.gitignore` | `core/target/`, `core/bindings/wasm/pkg/`, the check's `node_modules/`, the package's `.dart_tool/` |
| `doc/toolbox.md` | eleven rows: fmt, clippy, test, vector regeneration, wasm-pack build, the browser check, playwright install, the codegen install (2.13.0; the pin follows the Flutter pin), codegen generate, the Flutter binding build, the package's test |
| `doc/architecture/slices/schema.yml` | the `core` registries block; a paragraph on extensions that are owned and not opened |
| `doc/architecture/traps/schema.yml` | `core/doc/` among the scanned roots |
| `doc/architecture/slices/README.md` | the third row; "two registries" is three; the core's registry as a map |
| `doc/architecture.md`, `README.md`, `CLAUDE.md` | the core beside frontend and backend: the tree, the component list (the README's core bullet also names the wasm build's machine prerequisite), the three cargo lines |
| `doc/encryption.md` | the record-ids sentence names the Rust file beside the Dart one; one sentence under "Suite `aead-1`" names the Rust crate and the vectors |
| `doc/adr/0038-…md` | `built: partial` with `built_note`, `revised`, a `## Revisions` entry stating the storage outcome and the number, `binds` + `core/**`, `frontend/packages/keepclone_core/**`, `detail` + the core's page. No rationale claim edited |
| `doc/adr/0010-…md` | `binds` + `core/rust-toolchain.toml`, `core/Cargo.lock`, `frontend/packages/keepclone_core/pubspec.yaml`. Nothing else: the clang prerequisite is a machine requirement, stated on the core's page, not a pin |
| `doc/adr/README.md` | the 0038 row follows `built` |
| `doc/adr/0037-…/unlock-measurement.md` | the worker numbers under their own heading, and why they are not the same code as the 3.1 s |

Not this task's, in the same tree: `frontend/.fvmrc` (the maintainer's
bump, to 3.41.2 and then to 3.44.9) and `frontend/pubspec.lock` (the
SDK-pinned packages moved by `fvm flutter pub get` under it).

## Tests

Every Definition-of-done line, run on the finished tree with Flutter
3.41.2 and codegen 2.13.0; the three Flutter lines re-run on 3.44.9 (Dart
3.12.2) with the same outcome — see the log entry of 2026-09-16:

```text
cd core && cargo fmt --check                                 no diff
cd core && cargo clippy --all-targets -- -D warnings         clean
cd core && cargo test                                        46 tests, 0 failed
cd core && wasm-pack build bindings/wasm --release --target web   exit 0
node core/bindings/wasm/check/check.mjs --browser firefox    exit 0, passed: true
node core/bindings/wasm/check/check.mjs --browser chromium   exit 0, passed: true
cd core && cargo build -p keepclone-flutter                  builds
cd frontend/packages/keepclone_core && fvm flutter analyze   No issues found
cd frontend/packages/keepclone_core && fvm flutter test      16 tests, all passed
md5sum … && flutter_rust_bridge_codegen generate && md5sum -c   five files OK
cd frontend && fvm flutter test test/core/crypto_vectors_test.dart   6 tests passed
cd frontend && fvm flutter analyze                           11 issues, exit 1 —
                                                             all deprecated_member_use
                                                             infos the Flutter bump
                                                             raised in frontend/lib
                                                             and frontend/test files
                                                             this task does not
                                                             touch; see Follow-up
cairn arch check                                             no findings, 4 notices
                                                             (unused via — expected:
                                                             no .rs import is read)
cairn adr check                                              no findings
roady task check                                             no findings
narrow lines                                                 6 vectors; nothing in
                                                             frontend/lib; no reqwest
                                                             or port trait; one
                                                             getrandom_backend line;
                                                             channel 1.98.1; 2.13.0
                                                             once per manifest;
                                                             add_header parsed, no
                                                             header literal; F096 in
                                                             the detail file; built:
                                                             partial; the schema
                                                             block; toolbox loop silent
```

Per browser, from the check's YAML (review re-run; Phase B's and Phase
D's figures in `40-log.md`):

| | Firefox 153.0.4 | Chromium 153.0.8010.12 (Playwright 1.63.0) |
|---|---|---|
| `crossOriginIsolated` page / worker | true / true | true / true |
| `vfs` | `opfs-sahpool` | `opfs-sahpool` |
| `migratedTo` | 1 | 1 |
| counter, second worker | 1 → 2 | 1 → 2 |
| every vector file | passed | passed |
| `unlockMs` / recovery / `stretchMs` | 166 / 165 / 181 | 115 / 111 / 152 |
| `passed` | true | true |

Safari: not run, as `F090` recorded it.

By hand: `cairn context core/bindings/flutter/src/api.rs` returns the
slice, its edge, the two traps aimed at it and the pages to read next.

## Documentation

Updated: everything under "Edited" above, plus the core's own pages and
registry. The clang prerequisite is stated once for a fresh checkout,
on `core/doc/architecture.md` under the pins block, with the detail in
the trap on `core/doc/architecture/storage.md`; ADR-0010 does not carry
it. Deliberately left alone: `frontend/lib/**` (the specification,
ADR-0038 r7), `frontend/nginx.conf` and `frontend/Dockerfile` (parsed,
not copied), `doc/areas.yml`, `doc/prototype.md`, the design note, the
`sync_codec.dart` and `blob_envelope.dart` sentences in
`doc/encryption.md` (wire formats, F098's), ADR-0038's rationale and
diagram (r5's wording stands; the diagram's "rusqlite natively,
sqlite-wasm-rs with OPFS" is still what runs, through one crate),
`frontend/doc/architecture.md`'s note that nothing there is built against
the new records yet (still true of that tree).

## Follow-up

- **The Flutter bump's fallout in `frontend/`**, outside this task's
  files and left as found: `fvm flutter analyze` reports 11
  `deprecated_member_use` infos (`RadioListTile` `groupValue`/`onChanged`
  in `lib/notes/presentation/notes_list/widgets/sort_order_sheet.dart`
  and `lib/settings/presentation/widgets/choice_sheet.dart`; `hasFlag` in
  `test/notes/button_names_test.dart`, `note_card_test.dart`,
  `note_checkbox_test.dart`, `note_preview_view_test.dart`,
  `test/sync/sync_status_icon_test.dart`), so the client's own "analyze
  is clean" line fails until they move to `RadioGroup` and
  `flagsCollection`; `frontend/README.md` line 23 and
  `frontend/doc/architecture/layers.md` line 133 still say Flutter
  3.32.0; the full `fvm flutter test` suite was not run here. The
  client's migration to the bumped SDK is a change of its own, ahead of
  this task's commit.
- **Safari not run**, as with F090 and F092. The check takes
  `--browser firefox|chromium` only; a Safari run needs a Mac and a
  driver the script does not have.
- **`cairn arch check` notices.** Four "no import goes through any of
  its via" notices are permanent for the core: no `.rs` import is read.
  The plan expected them; whether the tool should silence them for a
  registry whose language it does not open is cairn's question.
- **The measured unlock is 20–30× below ADR-0037's** for the reason the
  detail file gives (a different implementation, not only a different
  thread). No ADR was edited for it; ADR-0037 is superseded.
- The codegen install pulled an unpinned `cargo-expand` into
  `~/.cargo/bin` beside it; nothing in the repository names it.

F097's first step: the facade grows a document (ADR-0039) beside the
`meta` table, migration 0002, and the wasm binding grows the messages a
DOM shell sends — `install_web_storage` stays the first call in a worker.
