# Plan — F101: sync every record as encrypted deltas and checkpoints from the core

**Three phases, one executor each, in sequence** on one branch. Phase A
is the server's wire (needs Docker). Phase B is the core's envelope,
the settings map and the engine against a fake server (no Docker).
Phase C is the native HTTP adapter, the facade, the live tests, the docs
and the ADR revisions (needs Docker for a stack of its own), the whole
done gate, `50-result.md` and `roady task review F101`. Each phase ends
with a `## Handoff after Phase <X>` entry in `40-log.md`: what passes,
the surface the next phase builds on, what deviated from this plan.

# Analysis

## The server today

- `backend/src/main/resources/db/migration/V1__init.sql` creates
  `sync_snapshots (seq, account_id, record_id, content_json, deleted,
  client_change_id)`; `V3__snapshot_content_bytes.sql` adds the generated
  `content_bytes` and re-creates `idx_sync_snapshots_account_record`.
- `sync/dto/SyncDtos.kt`: `SnapshotDto`, `PushRequest` with
  `expectedSeqByRecordId`, reason codes (`record_id_malformed`,
  `content_blank`, `content_too_large`, `record_group_refused`,
  `record_version_moved`), `RemoteSnapshotDto`, `PullResponse` with
  `storageByRecordId` on `records:fetch` only.
- `sync/SyncService.kt` groups a push per record under the account lock,
  checks the claim excluding the batch's own change ids (the trap on
  `wire-contract.md`), allocates contiguous `seq`s.
- `SyncController.kt`: `/sync/push`, `/sync/pull`, `DELETE
  /sync/records/{id}`, `/sync/records:fetch`, `/sync/snapshots:purge`.
  `SyncProperties.kt` holds `pullPageSize` and the maintenance numbers.
- Tests: `SyncApiTest.kt` (HTTP, Testcontainers), `PullCursorRaceTest`,
  `TombstoneCollectionTest`, cursor reconciliation. `backend/tool/
  smoke_test.py` drives push and pull with the claim.

## The core today

- `keepclone-crypto`: `aead` (XChaCha20-Poly1305), `Keyring` with epochs,
  `record_ids::settings_id`, six vector files under `vectors/`. No record
  envelope, no padding.
- `keepclone-storage`: one `Storage` over rusqlite with `MIGRATIONS`
  (step 0001: `meta`), `get`/`set` on `meta` only; no way for another
  crate to run SQL.
- `keepclone-document`: `Document` trait carrying the sync surface
  (`src/document.rs:224-246`), `LoroDocument`; `loro` named only in its
  manifest and `src/loro/`. `set_next_commit_timestamp` exists in Loro
  1.16.
- `keepclone-core` (facade): crypto primitives and `Storage`; depends on
  crypto and storage only. Bindings depend on the facade only.
- Slices: `core/doc/slices/<slice>/meta.yml`, checked by `cairn arch check`.

## The Dart specification, by behaviour

`frontend/lib/sync/domain/sync_engine.dart` (flush order),
`sync_scheduler.dart` (cadence, close, exit), `data/snapshot_queue.dart`
(outbox, schedule markers), `data/quarantine_repository.dart`,
`domain/outbox_hold.dart` (gate reasons), `domain/payload_format.dart`
(rungs), `domain/sync_codec.dart` (envelope), `domain/account_storage.dart`
(full account), `http_sync_transport.dart` (classification). Read for
behaviour, not line by line. What does not carry over: parents, fork
detection, the claim, `frozen-by-owning-domain`, the purge of a
predecessor, the rejoin reconciler, attachments.

# Implementation Strategy

## A — the server's wire

**Log row.** `V1__init.sql` gains on `sync_snapshots`: `kind varchar(10)`
(`checkpoint` | `delta`, null only on a tombstone, checked) and
`pulled_through_seq bigint` (non-null exactly on a checkpoint, checked).
The table comment's "No kind discriminator" paragraph is rewritten: `kind`
says what `seq` already implied about size, nothing about content
(ADR-0040 r3). No new migration file.

**Push.** `SnapshotDto` gains `kind` and `pulledThroughSeq`.
`PushRequest.expectedSeqByRecordId`, the claim check and
`RECORD_VERSION_MOVED` are deleted, with the trap about stale expectations.
New per-record refusals, beside the existing codes: `kind` missing or not
one of the two; a checkpoint without `pulled_through_seq`; a delta with
one; a `pulled_through_seq` above the account's `last_seq` before this
push. The group rule stands: one refused row refuses its record's group.

**Covered.** A row `r` of record `R` is *covered* by a checkpoint `c` of
`R` when `c.seq > r.seq` and `c.pulled_through_seq >= r.seq`. Tombstones
are never covered.

**Pull and fetch.** Both omit a row covered by a checkpoint present in
the log at read time. The cursor still advances past omitted rows, and
`next_cursor` keeps its meaning. `records:fetch` returns, per named
record, the rows no checkpoint covers; `storageByRecordId` still counts
every stored row.

**Retention and compaction.** In the same transaction as a push that
stored a checkpoint for `R`: keep the `checkpointsKept` newest checkpoints
(`keepclone.sync.checkpoints-kept`, default 3), keep every row no retained
checkpoint covers, delete the rest of `R`'s rows. The newest row of a
record is never deleted (it is either the newest checkpoint or uncovered).
`backend/CLAUDE.md`'s "never delete part of a note's history as a side
effect of ordinary work" becomes the one rule that permits it: compaction
behind a covering checkpoint, and nothing else.

**API version.** Unchanged (maintainer: nothing shipped).

## B — the core's envelope, the settings map, the engine

**Padding (crypto crate).** `padded_length(n) = 512` when `n <= 512`,
else Padmé: `E = floor(log2 n)`, `S = floor(log2 E) + 1`, `z = E - S`,
`mask = 2^z - 1`, `(n + mask) & !mask`. The padded plaintext is
`u32 BE body length ‖ body ‖ zeros` to `padded_length(4 + body length)`.
Unpadding refuses a length prefix beyond the plaintext or non-zero fill.
A vector file `vectors/padding.json` pins lengths around the floor and
across several Padmé buckets, with a body and its padded bytes for a few.

**Record envelope (crypto crate).** `seal_record(keyring, record_id,
body)` and `open_record(keyring, record_id, envelope)` implement
`doc/encryption.md`'s envelope: a fresh content key per row wrapped under
the active epoch, the record id's UTF-8 bound as AAD into both seals,
base64url without padding, `v: 1`, `enc: "aead-1"`; the body padded
before sealing. `enc: "none"` opens; any other suite is a typed
`UnsupportedSuite` the engine quarantines.

**Sealed body (sync crate).** `u16 BE header length ‖ header JSON
{"type", "format", "min_read", "min_write"} ‖ document bytes`. `type` is
`settings` in this task (F098 adds `labels`, `devices`, `note`); format
generation 1. A reader holds a row whose `min_read` is above its
generation or whose `type` it does not know (quarantine); a record whose
newest row's `min_write` is above its generation is gated
`needs-a-newer-writer`.

**The sync surface as its own trait (document crate).** `trait
SyncSurface { version, export_delta, export_checkpoint, from_checkpoint,
import }` split out of `Document` (`Document: SyncSurface`), with
`ImportOutcome` and the errors unchanged. A new `MapRecord` in
`src/loro/` implements it: a Loro map of string keys to JSON scalars
(string, integer, bool; setting none removes), `set`, `get`, `entries`;
its checkpoint is a full snapshot with history (account records are
tiny, so they never refuse a delta; the horizon is notes-only, F098).
Commit timestamps come from a timestamp the caller passes, so the Clock
port drives them.

**Storage.** `keepclone-storage` gains migration step 0002 with the sync
tables, and a `transaction(|tx| …)` giving a crate a rusqlite
transaction; `meta` stays. The SQL is sync's, written in the storage
crate's single list so one `user_version` orders it. Tables:

```yaml
sync_records:     record_id, type, document (local bytes, full export),
                  exported_version (through the newest queued or pushed
                  row), has_checkpoint (the log holds one), due_at (null |
                  millis: the written-down schedule), tombstoned
sync_outbox:      client_change_id, record_id, position, kind,
                  envelope, exported_version, pulled_through_seq,
                  status (queued | held), hold_reason
sync_quarantine:  seq, record_id, client_change_id, kind, envelope,
                  error_type, app_version
sync_cursor:      one row: cursor, account_state (ok | full |
                  upgrade_required | signed_out), the storage baseline
                  read after a full refusal; whether this process has
                  pulled is memory, never a column
```

**Engine (new crate `keepclone-sync`).** Depends on crypto, storage,
document, `serde`, `serde_json`, `thiserror`. Ports are traits with
native `async fn`, used through generics:

```yaml
Http:  send(Request {method, path, headers, body}) -> Result<Response, Unreachable>
Clock: now_millis() -> i64
```

The engine holds base URL, token, API version header, keyring, the
cadence (5 s default, a constructor value; F098 wires the account's
`snapshot_cadence_seconds`) and a checkpoint policy seam
(`wants_checkpoint(record) -> bool`, default false; a record the log
holds no checkpoint of always pushes one).

```yaml
record_changed(id, now):  due_at = now + cadence  (quiet restarts it)
close(id, now):           due_at = now
sync_pass(now):
  1 retry quarantine      oldest first; a row that now opens applies
  2 pull to drain         page by page: open, import, or hold; tombstone
                          drops the record, its rows and holds; cursor
                          persisted with each page's effects in one
                          transaction; a row carrying a queued
                          client_change_id of ours retires that row
  3 materialise due       export since exported_version: a checkpoint
                          (pulled_through_seq = cursor) when the log
                          holds none or the policy asks and the record
                          has no held or pending row, else a delta;
                          seal; queue; due_at = null
  4 gate                  frozen-by-quarantine | rejected-permanently |
                          needs-a-newer-writer; account full holds
                          nothing and pauses rows that add bytes
  5 push queued           one batch in position order; ack deletes the
                          stored rows, rejected rows are held
                          rejected-permanently; account_full sets the
                          state and reads GET /account/storage
  6 echo                  first_seq == cursor + 1 advances the cursor to
                          last_seq; otherwise the next pull drops them
flush_on_exit(now):       seal everything owed; when the last completed
                          pull is inside HORIZON - EXIT_WITHOUT_PULL_MARGIN
                          push deltas without pulling; otherwise pull
                          first; never a checkpoint without a pull in the
                          same flush (orchestrator, 2026-09-17)
```

**Corrected during Phase B (orchestrator, 2026-09-17).** The server
stores no `pulled_through_seq`: a checkpoint push deletes its record's
deltas at or below it and all but the three newest checkpoints; reads
return a record's newest checkpoint plus stored deltas and tombstones; a
checkpoint whose position is below the record's newest stored checkpoint
is refused `pulled_through_seq_behind_checkpoint`, which the engine
answers by pulling, sealing again and pushing once more, holding nothing.
An `account_full` refusal holds nothing and stops no checkpoint: on a
full account the engine folds each waiting record into one checkpoint,
which the server stores when compaction frees what it adds. The `Fake`
paragraph's "no coverage, no compaction" is superseded: `FakeServer`
compacts and refuses as the server does. `40-log.md` has the detail.

Classification: unreachable, 5xx, 429 end the pass with rows queued;
426 sets `upgrade_required` and stops passes; 401 sets `signed_out`; a
refused record in a 200 is held. A later edit of a held record re-exports
from `exported_version` of the last *delivered* row and drops the held
row (it is superseded, the delta covers it). `rejected-permanently` is
otherwise cleared only by a retry call. Retry events: every pass, a
keyring change, an app version different from the held row's. Details
reported carry record id, `seq`, `type` when known, kind, reason, error
type, app version, never bytes.

**Fake.** `FakeServer` in the sync crate's test support implements
`Http` over an in-memory log: push with contiguous seq and idempotency by
change id, pull by cursor with a page size, tombstones, `records:fetch`,
`/account/storage`, and injected faults (unreachable, 5xx, 426, 401,
account_full, a refused record). No coverage, no compaction: those are
the backend's, tested there and live.

## C — adapter, facade, live tests

`reqwest` (rustls, no default features) is the native `Http`, in
`keepclone-sync` under a native-only target dependency; the wasm adapter
is F099's. What it buys: HTTP/1.1 and TLS without writing either; what it
costs: tokio and hyper in the native build. `tokio` is a dev-dependency
for `#[tokio::test]` and the live tests.

The facade gains `Account` (open over a `Storage`, a keyring, server
config and a token), `settings_get`/`settings_set`, `sync_pass`,
`flush_on_exit`, `close_record`, `status` (held and quarantined depth and
details, account state, last completed pass), and re-exports nothing from
behind it. Bindings are not changed; F099 and F100 expose it.

Live tests: `core/crates/keepclone-core/tests/live_sync.rs`, every test
`#[ignore]`, reading `KEEPCLONE_SERVER_URL` and failing when it is unset
or unreachable. Test support creates an account (`POST /accounts`) and
enrols devices (`POST /auth/enrol`) over the adapter, and generates a
keyring locally; nothing uploads key material.

## Shapes rejected on the way

- **Whole-record last-writer-wins rows for labels, settings and devices**
  beside deltas for notes: two sync paths; the maintainer took one.
- **A compaction pass in the daily maintenance job**: storage grows
  between passes and the invariant is harder to test than inside the push
  that creates the covering checkpoint.
- **`kind` inside the sealed payload**: the server needs it to answer
  pull and to compact (ADR-0040).
- **Pushing on exit without a pull**: a device back after the horizon
  would push a delta nobody can import (F098's fork is decided on pull).
- **Renaming `sync_snapshots`, `SnapshotDto`, `snapshots:purge`**: churn
  with no behaviour; the docs say a row is a delta or a checkpoint.
- **A fake that reimplements coverage and compaction**: a second server
  to keep true; the backend tests and the live run own that.
- **Keeping `parent_change_id` in the sealed header**: the document's
  version is the parent now (ADR-0040's refinement of ADR-0027).

# Files to Modify

```yaml
# Phase A
backend/src/main/resources/db/migration/V1__init.sql:   kind, pulled_through_seq, checks, comment
backend/src/main/kotlin/com/keepclone/backend/sync/dto/SyncDtos.kt: fields, codes, claim gone
backend/src/main/kotlin/com/keepclone/backend/sync/SyncService.kt:  validation, coverage, compaction
backend/src/main/kotlin/com/keepclone/backend/sync/SnapshotsRepository.kt: covered-row queries, deletes
backend/src/main/kotlin/com/keepclone/backend/sync/SyncSnapshotStorage.kt: if the columns reach it
backend/src/main/kotlin/com/keepclone/backend/sync/SyncProperties.kt: checkpointsKept
backend/src/main/resources/application*.yml:            the setting, if properties are listed there
backend/src/test/kotlin/com/keepclone/backend/sync/*:   claim tests out, kind/coverage/compaction in
backend/tool/smoke_test.py:                             kind, position, no claim
backend/CLAUDE.md, backend/doc/architecture/{api,persistence}.md: the rules and the endpoints
frontend/test_live/:                                    deleted
frontend/.dockerignore, frontend/README.md, frontend/CLAUDE.md,
frontend/doc/architecture/testing.md, frontend/doc/slices/sync/meta.yml,
frontend/doc/slices/test-support/test-support.md, doc/architecture/slices/schema.yml,
backend/doc/architecture/testing.md, CLAUDE.md (the one test_live line),
doc/toolbox.md (the test_live row and its mentions):     no reference to a deleted directory
# Phase B
core/Cargo.toml:                                        members already glob; workspace deps
core/crates/keepclone-crypto/src/{padding,record_envelope}.rs, lib.rs, vectors/padding.json, tests/
core/crates/keepclone-storage/src/{migrations,lib}.rs, tests/storage.rs
core/crates/keepclone-document/src/{document,lib}.rs, src/loro/map_record.rs, tests/map_record.rs
core/crates/keepclone-sync/**:                          new crate, tests, test support, FakeServer
core/doc/slices/sync/{meta.yml,sync.md}, core/doc/slices/README.md, core/doc/slices/*/meta.yml (edges)
# Phase C
core/crates/keepclone-sync/src/http/native.rs, Cargo.toml
core/crates/keepclone-core/{Cargo.toml,src/lib.rs,src/account.rs,tests/live_sync.rs}
core/doc/architecture.md, core/doc/architecture/sync.md (new), core/CLAUDE.md (layout)
doc/architecture/{wire-contract,history,sync-loop}.md, doc/architecture.md (index lines)
doc/encryption.md, doc/security.md, doc/toolbox.md (live row)
doc/adr/{0012,0016,0018,0024,0026,0027,0028,0040,0041}*.md, doc/adr/README.md (titles)
```

# Task Checklist

## Phase A — the server's wire (Docker)

1. Baseline: `cd backend && ./gradlew test` green before the first edit.
2. `V1__init.sql`: the two columns and their checks; the comment.
3. DTOs: `kind`, `pulledThroughSeq` on push and pull rows; the claim and
   `record_version_moved` deleted; the new reason codes.
4. Push validation per record, as in A.
5. Pull and `records:fetch` omit covered rows.
6. Compaction in the checkpoint's push transaction; `checkpointsKept`.
7. Tests (HTTP, behaviour-named), proving:
   - a delta pushed between a writer's pull and its checkpoint survives
     compaction and reaches a fresh device's pull;
   - two checkpoints from writers with different pulled positions do not
     drop a row only the older one covered;
   - a fresh device's pull of a record with more than three checkpoints
     and a tail returns the newest checkpoint and the tail;
   - after compaction at most three checkpoints plus uncovered ones remain;
   - each new refusal refuses its record only;
   - a replayed checkpoint push stores nothing new and compacts nothing
     more;
   - a device whose cursor sits among compacted rows pulls without a gap
     in what it can import (the checkpoint arrives).
8. Delete the claim tests; keep every other existing guarantee green.
9. `smoke_test.py` on the new wire; run it against a stack of your own.
10. Delete `frontend/test_live/` and every reference listed above.
11. `backend/CLAUDE.md` rules and `backend/doc/architecture/` pages.
12. Handoff entry.

## Phase B — envelope, settings map, engine (no Docker)

13. Padding with its vector; the record envelope; splice and suite tests.
14. `SyncSurface` split; `MapRecord` with caller-supplied timestamps;
    tests: concurrent sets of different keys merge, one key converges to
    one value on both arrival orders, a removal and a set converge, a
    checkpoint opens and accepts a delta from before it.
15. Storage step 0002 and `transaction`; a migrated file from step 1
    reaches step 2.
16. `keepclone-sync`: the header, records, outbox, cursor, quarantine,
    gate, pass, exit flush, classification, account full, echo.
17. `FakeServer` and engine tests proving the fake-server criteria in the
    description, plus: a checkpoint is never written while its record has
    a held or pending row; a killed process (engine dropped, storage
    reopened) resumes owing a scheduled edit; exit flush before any pull
    pushes nothing; an echoed row is not imported twice and is retired by
    change id when the ack was lost; a tombstone clears the record's
    outbox and holds; no report detail contains envelope bytes.
18. The `sync` slice in `core/doc/slices/`; `cairn arch check`.
19. Handoff entry.

## Phase C — adapter, facade, live, docs, ADRs (Docker)

20. `reqwest` adapter; the facade's `Account`.
21. Bring up a stack of your own (`WEB_PORT=9101 BACKEND_PORT=8101 docker
    compose -p keepclone-f101 up --build -d`), run the live tests proving
    the live criteria, take it down with `-v`.
22. Toolbox row for the live run; `core/doc/architecture/sync.md`
    (engine, ports, tables, the pass, the header, what is F098's) and the
    index; `doc/architecture/{wire-contract,history,sync-loop}.md`
    rewritten for rows as deltas and checkpoints, coverage, compaction,
    the pass without forks or the claim; `doc/encryption.md` (padding, the
    header, `kind` beside the record id rather than inside); `security.md`
    (a padded length; `kind` and `pulled_through_seq` teach nothing `seq`
    and the cursor did not).
23. ADR revisions, each a dated Revisions entry, `built`/`built_note`
    true to the code, edges re-checked:
    - ADR-0040: scope from notes to every record, the maintainer's
      decision; r8 revised; `built: partial` (notes and the horizon F098).
    - ADR-0018: every record is a document; a map replaces the per-entry
      hand merge.
    - ADR-0041: every record payload; the frame; `built: full`.
    - ADR-0012: `kind` and `pulled_through_seq` on the row; compaction
      behind a covering checkpoint; the claim removed.
    - ADR-0016: retention is three checkpoints and coverage; purging a
      predecessor is gone.
    - ADR-0027: no claim; keep-both is only F098's horizon fork.
    - ADR-0028: `conflict` and `frozen-by-owning-domain` go; the reason
      for freezing outbound is that a checkpoint would claim to cover a
      held row.
    - ADR-0024: §2's outbound reason restated as above.
    - ADR-0026: the rungs live in the sealed header; generation 1 stands.
24. Whole done gate; `50-result.md`; `roady task review F101`.

# Boundaries

- **The server never opens `content_json`.** Coverage and compaction
  read `kind`, `seq` and `pulled_through_seq` only (ADR-0001).
- **`frontend/lib/**` is untouched.** The Dart client stops syncing and
  that is accepted; `frontend/test_live/` is deleted, nothing else under
  `frontend/` changes except the lines that name it.
- **No new migration file**; `V2`–`V5` are not edited.
- **No API version, envelope `v` or format generation bump.**
- **`loro` stays in `keepclone-document`'s manifest and `src/loro/`.**
  The sync crate speaks `SyncSurface`.
- **Bindings (`core/bindings/**`) and the playground are not changed.**
- **Existing `Document` operations and their tests do not change**; the
  trait split is a move, not a rename of any method.
- **No record type but `settings`**, and no meaning for its keys: no
  pointers, no `recovery_kit_saved` rule, no cadence read from it. Labels,
  devices, notes, bootstrap and the checkpoint tail rule are F098's.
- **No horizon, no shallow checkpoint, no fork, no `forked_from`.**
- **No rejoin reconciliation, no attachments, no background sync.**
- **Live tests never touch the shared stack on `:8080`**, and never
  rebuild it: the edited `V1` fails Flyway's checksum on its volume.
- **Phase A touches no `core/` file; Phase B touches no `backend/` file
  and no doc outside `core/doc/slices/`; Phase C changes no server
  behaviour.**

# Definition of done

Each toolchain line is its `doc/toolbox.md` row. `A`, `B`, `C` mark the
phase that must pass it; Phase C runs all.

```sh
cd backend && ./gradlew test                                  # A: green (Docker)
cd core && cargo fmt --check                                  # B: clean
cd core && cargo clippy --all-targets -- -D warnings          # B: clean
cd core && cargo test                                         # B: green, no network
cd core && cargo build --target wasm32-unknown-unknown \
    -p keepclone-wasm                                         # B: builds
cairn arch check                                              # B: no new finding
                                                              #   but the sync
                                                              #   slice's 3 "unused"
                                                              #   edge notices
WEB_PORT=9101 BACKEND_PORT=8101 \
    docker compose -p keepclone-f101 up --build -d            # A, C
cd backend && python3 tool/smoke_test.py \
    --base-url http://localhost:8101 --web-url http://localhost:9101   # A: all pass
cd core && KEEPCLONE_SERVER_URL=http://localhost:8101 \
    cargo test -p keepclone-core --test live_sync -- --ignored         # C: green
docker compose -p keepclone-f101 down -v                      # A, C
cairn adr check                                               # C: no findings
roady task check                                              # C: no findings

grep -rn "expectedSeq\|record_version_moved\|RECORD_VERSION_MOVED" \
    backend/src backend/tool doc/architecture                 # A: nothing
test -d frontend/test_live || echo gone                       # A: gone
grep -rn "test_live" --exclude-dir={node_modules,target,.git,build,.dart_tool} .   # A: nothing
grep -rn "a delta pushed between" backend/src/test          # A: one test
grep -rn "loro" core/crates/keepclone-sync/Cargo.toml         # B: nothing
grep -rn "loro::" core/crates/keepclone-sync                  # B: nothing
cd core && cargo test -p keepclone-crypto -- --list 2>/dev/null | grep -c padding
                                                              # B: 1 or more
grep -n "^built:" doc/adr/0041-note-payloads-are-padded.md    # C: built: full
grep -n "^built:" doc/adr/0040-*.md                           # C: built: partial
git diff --stat -- frontend/lib core/bindings core/playground # all: empty
```

# Risks

- **R1 — coverage on a pull page is not what a later page sees.** A row
  omitted because a checkpoint later in the log covers it must still be
  covered by a retained checkpoint when the device reaches it, across a
  compaction between two pages. What would show it: a pull test with a
  page size of one and a compaction between pages that loses a row.
- **R2 — `pulled_through_seq` misses a row the writer imported out of
  order.** A row pending in the document (its dependency held) is past the
  cursor but not in the checkpoint; the no-checkpoint-while-pending rule
  is what prevents a drop. What would show it: an engine test with a held
  row and a policy asking for a checkpoint.
- **R3 — Flyway rejects the edited `V1` on an existing volume.** Every
  stack the executor builds must be a fresh project with `down -v`; the
  shared stack's owner learns it when they rebuild. Say so in the result.
- **R4 — async ports in a sync facade.** A binding needs a runtime (frb
  has one, wasm has the browser's). If a generic `async fn` trait does not
  compile for wasm or cannot be named in the facade, the fallback is
  boxed futures in the port; decide in Phase B and log it.
- **R5 — Loro map timestamps and the Clock.** If a caller-supplied
  timestamp does not reach a map commit, the F098 horizon cannot be
  tested with a fake clock; Phase B's `MapRecord` test proves it.
- **R6 — the facade grows a surface F099 would shape differently.** Keep
  it to what the live tests drive; F099 may reshape it.
