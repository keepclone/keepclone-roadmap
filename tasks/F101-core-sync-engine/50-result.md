# Result — F101

## Commit

```text
feat(sync): sync every record as padded deltas and checkpoints from the core

The core had no sync, and the server stored whole-record rows guarded
by a per-record compare-and-swap. Every record is now a CRDT document:
the core seals each edit as a padded delta or checkpoint, and the
server stores kind beside the record id and compacts a record behind
the position a checkpoint push carries, never storing it.

The engine is keepclone-sync (outbox, cursor, quarantine, gate, exit
flush, full account) over reqwest natively; the facade's Account syncs
the settings record, proven live against a backend of its own. The
Dart client does not sync against this wire until F100.

Closes F101
```

## Summary

- **Server** (Phase A): `sync_snapshots.kind`; a checkpoint push carries
  `pulled_through_seq`, deletes the record's deltas at or below it and all
  but three checkpoints in the same transaction, and never stores the
  position; reads return a record's newest checkpoint plus stored deltas
  and tombstones; refusals `kind_invalid`, `pulled_through_seq_missing |
  unexpected | out_of_range | behind_checkpoint`; a full account stores a
  checkpoint that frees at least what it adds. The claim is gone.
- **Core** (Phase B): padding (512 floor, Padmé) and the record envelope in
  `keepclone-crypto` with a vector; `MapRecord` and `SyncSurface` in
  `keepclone-document`; migration 0002 and `Storage::transaction`; the
  engine in `keepclone-sync` against `FakeServer`.
- **Adapter, facade, live** (Phase C): `NativeHttp` over `reqwest`; the
  facade's native-only `Account` (settings get/set, pass, exit flush,
  close, delete, status) in its own types; five live tests.
- **Docs and decisions**: the wire, history, sync loop, encryption,
  security and the core's sync page describe what was built; nine ADRs
  revised as planned, plus ADR-0035 and ADR-0038.

Where to look first: `core/crates/keepclone-sync/src/{pass,seal,push}.rs`,
`backend/.../sync/SyncService.kt`, `doc/security.md`, ADR-0040.

## Changes

```yaml
backend:
  V1__init.sql:                 kind column and checks; comment
  sync/SyncService.kt, SnapshotsRepository.kt, Savepoints.kt, dto/SyncDtos.kt,
  SyncProperties.kt, application.yml: validation, compaction, reads,
                                the full-account savepoint probe, checkpoints-kept
  src/test/**:                  claim tests out; CheckpointCompactionApiTest
                                (19); storage-ceiling checkpoint tests
  tool/smoke_test.py:           kind and position, no claim
  CLAUDE.md, README.md, doc/**: the rules, the endpoints, the schema slice
core:
  Cargo.toml, Cargo.lock:       reqwest (rustls), tokio (dev)
  crates/keepclone-crypto:      padding.rs, record_envelope.rs, vectors/padding.json, tests
  crates/keepclone-storage:     migration 0002, transaction, tests
  crates/keepclone-document:    SyncSurface, loro/map_record.rs, tests
  crates/keepclone-sync/**:     the engine; src/http/native.rs (NativeHttp);
                                tests/ with FakeServer
  crates/keepclone-core:        src/account.rs (Account), storage.rs helpers,
                                lib.rs exports; tests/account.rs,
                                tests/live_sync.rs (ignored), tests/storage.rs
  bindings/wasm/check/check.mjs: SCHEMA_VERSION = 2, migratedToLatest
  CLAUDE.md, doc/architecture.md, doc/architecture/{sync (new),storage,bindings}.md,
  doc/slices/**:                layout, eight slices, the sync page, edges
frontend:
  test_live/:                   deleted, and every line naming it
  packages/keepclone_core/test/crypto_vectors_test.dart: schema version 2
doc:
  adr/0012 0016 0018 0024 0026 0027 0028 0035 0038 0040 0041, README.md
  architecture.md, architecture/{wire-contract,history,sync-loop,records,
  account-records,versioning}.md, encryption.md, security.md, toolbox.md
  (live row), architecture/slices/schema.yml
CLAUDE.md:                      the live sync tests among the by-hand checks
```

## Tests

```text
cd backend && ./gradlew test                   green (192)
cd core && cargo fmt --check / clippy -D warnings   clean / clean
cd core && cargo test                          384 passed, 0 failed, 5 ignored
cargo build --target wasm32 -p keepclone-wasm  builds; its clippy clean
cairn arch check                               10 notices, all "unused" edges
                                               (Phase B's 8 + the facade's 2)
own stack -p keepclone-f101 (web 9111, backend 8101), taken down with -v
smoke_test.py                                  117/117
live_sync -- --ignored                         5 passed: different keys, one
                                               key, fresh device reads a
                                               checkpoint and its tail,
                                               replayed push, deletion
cairn adr check / roady task check             no findings / no findings
Phase A/B greps                                as the plan expects
built: ADR-0041 / ADR-0040                     full / partial
git diff --stat frontend/lib core/bindings core/playground
                                               check.mjs only (lifted boundary)
browser check (firefox, chromium)              passed: true, both
Flutter binding host build + package test      16 passed; analyze clean
playground build + scenarios.mjs               15 of 15 passed
```

By hand: with `KEEPCLONE_SERVER_URL` unset, and against the stack after
`down -v`, every live test fails rather than passing.

## Documentation

Updated: every page the plan's Phase C names, the core slice pages and
index, `core/CLAUDE.md`, `storage.md`, `bindings.md`, the toolbox's live
row, root `CLAUDE.md`'s by-hand checks. Also made true in this change:
`doc/architecture/{scope-and-limits,deletion,records,account-records}.md`,
`doc/prototype.md` (sync and concurrent edits unticked, with what the core
builds and what F098/F100 do), `doc/encryption.md`'s quarantine and kit
sentences, and the whole-record sentences in ADR-0018 and ADR-0024's body.
Traps on `core/doc/architecture/sync.md`: a checkpoint needs a pull in the
same sync, the behind-checkpoint refusal is a retry, local bytes must keep
history, the native adapter needs tokio, ports return `impl Future`.
Left alone by rule: `doc/design-notes/` (dated), ADR `## Revisions`
entries, and ADR-0027's "The defect this closes", that record's argument.

## Follow-up

- **F098: a local export that keeps a note's history.** A record's local
  bytes are `export_checkpoint()`, which for a note is shallow; deltas are
  exported since `exported_version` or `delivered_version`, which can be
  behind that root. Notes need `RecordDocument::to_local` backed by a
  full-history export before they go through the engine.
- **F098: `POST /sync/snapshots:purge`** stays on the server and the core
  never calls it; ADR-0016's second retention rule has no job. Decide
  whether the endpoint goes.
- **F099/F100:** `Account` is native only; the browser's `fetch` adapter
  and each shell's runtime are theirs. `reqwest` brings `aws-lc-rs` (C)
  into the Flutter binding's native builds; an Android cross build was not
  run. The facade surface is what the live tests drive (R6).
- **Phase B's open veto:** `SyncSurface` is a blanket impl beside
  `Document`, not a supertrait split, because the playground was frozen.
- **The shared `:8080` stack** must be taken down with `-v` before it is
  rebuilt on this branch: `V1__init.sql` is edited in place and Flyway
  refuses the old volume's checksum (R3).
