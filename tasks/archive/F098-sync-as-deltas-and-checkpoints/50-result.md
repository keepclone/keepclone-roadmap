# Result — F098

## Commit

```text
feat(sync): make every record a document the core syncs, and keep a copy past the horizon

Labels, device names and notes had no path through the core: only the
settings record synced, a checkpoint was written once per record, and a
note's checkpoint either kept its whole history or turned any device a
few edits behind into a fork. Every record now syncs as a CRDT document
under one merge rule; a checkpoint is written once the deltas since the
last weigh what it does; a note's checkpoint and local history are cut
at a ninety-day horizon; and only a device behind it keeps its edit as
a copy, with a notice. A fresh device finds the labels and devices
records through the settings before it pulls. Proven on the fake server
and live, including every row of the convergence table.

Closes F098
```

## Summary

Three phases over F101's engine. **Document crate**: a horizon checkpoint
(`export_checkpoint_at`), local compaction (`compact_to`), a local export
that keeps history, caller-stamped commits with no clock read, a
`BehindCut` error for a checkpoint cut after missing history (Loro itself
reports it pending), `forked_from`/`copy_cause` registers, and the
`Settings`, `Labels`, `Devices` views over `MapRecord`. **Sync crate and
facade**: record types `labels`, `devices`, `note`; the tail-as-large-as-
checkpoint rule; the fork on a pulled note checkpoint in one transaction;
bootstrap through `records:fetch`; adopt-and-republish for the pointer
race; one active label per name; cadence from settings; compaction of idle
notes; `Account` gains notes, labels, device names, bootstrap and fork
notices. **Phase C**: live convergence tests, docs, ADRs.

Where to look first: `keepclone-sync/src/fork.rs` (the fork),
`keepclone-document/src/loro/horizon.rs` and `loro/document.rs`'s import
(the cut and `BehindCut`), `keepclone-sync/src/account_records.rs` (the
pointer race and duplicate names).

## Changes

```yaml
keepclone-document:
  src/document.rs, lib.rs:     SyncSurface gains export_checkpoint_at,
                               compact_to, export_local, from_local;
                               DocumentError::BehindCut; stamp_commits_at
  src/loro/document.rs:        stamped commits, record timestamps off,
                               import refuses a cut past this history
  src/loro/horizon.rs:         finds the causally closed cut
  src/loro/map_record.rs:      full-history checkpoint at any horizon
  src/model.rs:                MetaKey::ForkedFrom, CopyCause
  src/session.rs:              stamp_commits_at passed through
  src/account.rs, account/:    Settings, Labels, Devices views
  tests/sync_surface.rs, account_records.rs, checklist.rs, document.rs
keepclone-storage:
  src/migrations.rs:           0003: checkpoint/deltas bytes, created_here,
                               compact_due, refetch_due, sync_notices
keepclone-sync:
  src/header.rs, records.rs:   four record types
  src/engine.rs:               TailAsLargeAsCheckpoint, write_records,
                               open/close, notices, cadence from settings
  src/pass.rs:                 refetch, account records, compaction steps
  src/fork.rs, fetch.rs, compact.rs, account_records.rs: new, as named
  src/apply.rs, seal.rs, push.rs, store.rs, status.rs, wire.rs: sizes,
                               BehindCut → fork, BehindCheckpoint → held
  tests/notes.rs, account_records.rs, holds.rs, server_states.rs, support
keepclone-core:
  src/account.rs, account/notes.rs, account/labels.rs: the facade surface
  tests/account_sync.rs:       the facade over the engine's FakeServer
  tests/live_convergence.rs:   14 live tests
  tests/live_support/mod.rs:   live helpers shared with live_sync.rs,
                               plus a TestClock per device
core/playground/src/lib.rs:    documents created and stamped at the
                               page's time (no clock fallback)
docs:
  core/doc/architecture/{sync,document,playground}.md, architecture.md
  core/doc/slices/{application,sync,document}/
  doc/architecture/{records,account-records,sync-loop,history,deletion,
    scope-and-limits}.md, doc/architecture.md, doc/security.md,
    doc/encryption.md, doc/prototype.md, doc/toolbox.md,
    doc/differences-from-keep.md
  doc/adr/{0016,0018,0027,0039,0040}, 0039's state-size.md, README.md
```

## Tests

```text
cd core && cargo fmt --check                        clean
cd core && cargo clippy --all-targets -D warnings   clean
cd core && cargo test                               433 passed, 0 failed,
                                                    19 ignored (live)
cargo build --target wasm32 -p keepclone-wasm       builds
cairn arch check                                    10 "unused" notices,
                                                    as before the branch
live_sync (own stack, :8102), twice                 5 passed
live_convergence (own stack, :8102), twice          14 passed
docker compose -p keepclone-f098 down -v            done
cairn adr check / roady task check                  no findings
playground driver                                   15 of 15 passed
gate greps                                          1, 1, nothing,
                                                    built: partial
git diff --stat backend frontend core/bindings      empty
```

Engine and facade tests on the fake cover the checkpoint rule on both
sides, the horizon cut, compaction after close, the fork (copy, dropped
rows, reset, refetch, notice, once), no fork within the horizon, a
receiver holding, bootstrap order, the pointer race, duplicate names,
purge stripping notes, a repair pushed. Live, each convergence-table row,
labels (different names, one name, concurrent rename), a device name, a
fresh device's bootstrap, a repair, and the horizon both ways. Backend
untouched, so `./gradlew test` was not run. No browser check: the plan
names none.

## Documentation

Core `sync.md` rewritten for what is built: four types, the tables, the
ten-step pass, the checkpoint rule, the horizon and local compaction, the
fork (SD), bootstrap and the pointer race, the live tests. Core
`document.md`: the sync surface, the cut, and traps for `BehindCheckpoint`,
Loro parking a cut checkpoint as pending, and stamp clamping; timestamps
from the caller. Root pages: records and account records as documents,
the fork in `sync-loop.md`, the horizon in `history.md`, the checkpoint
rule in scope-and-limits. `security.md`'s label residual corrected (see
Follow-up). `differences-from-keep.md`: the copy after ninety days,
describing ours only. ADR-0016/0018/0027/0039/0040: `built_note` and a
Revisions entry each (0016 note only); all stay `built: partial`, since no
shell renders or syncs through the core. `doc/design-notes/` left alone:
dated thinking.

## Decisions

The maintainer settled the defaults taken during execution (2026-09-17):
duplicate label names keep the lowest id (only a deterministic tie-break
matters); name matching folds case and `ß` only, for now; a note with
nothing to lose resets without a copy; a losing labels or devices record
stays on the server unread (little data, and account deletion, filed
separately for v4, removes everything).

## Follow-up

Found here, not done:

- **A purged label's name stays in the labels record's history.** Account
  records keep their whole history, so the name is in every checkpoint of
  that record; ADR-0040's client compaction of deleted content applies to
  notes only. Whether account records need a horizon (or a purge rewrites
  the record from a fresh document) is a decision.
- **A copy whose lowest neighbour rank this build cannot insert before**
  keeps the note's rank (or a new note gets none).

For F099 / F100:

- The facade surface is what the tests drive and may be reshaped; `Account`
  is native only, and the browser's `fetch` adapter is F099's.
- Fork notices (`fork_notices`, `acknowledge_fork_notice`) have no screen.
- `Account::bootstrap` is the call a shell makes on a freshly enrolled
  device instead of its first pass.
