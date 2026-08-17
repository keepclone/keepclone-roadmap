# Analysis

The mechanism is decided end-to-end in ADR-0027; nothing is left to argue.
The work is cross-cutting but each piece is small, and the order below
keeps every intermediate state shippable.

Depends on T004 (per-domain applyRemote) and T015 (the registry that
`resolveFork` hangs off). U002 (outbox, done) already gives rows a stable
`clientChangeId` and delete-on-ack.

**Moved ahead of U001 on 2026-08-12, and U001 now blocks on this task.**
ADR-0030 gives keep-both a second caller: a closing editor session releasing
a version that was held while the user typed. So **keep-both is a method of
the notes domain that the gate calls**, not a branch inside the gate — a
second implementation would be a second answer to "which side is the note".
Two consequences for the work below: give it a callable seam and cover it
directly in tests, and expect U001 to add a second entry point rather than a
second copy.

# Implementation Strategy

Additive wire first (pull DTO), then head tracking, then the parent stamp,
then detection + resolution. Detection without resolution would hold rows
with nowhere to put them, so land keep-both in the same change as the
check.

# Files to Modify

- backend `sync/dto/SyncDtos.kt` + `SyncService.pull` — expose
  `client_change_id` per row.
- `frontend/lib/sync/domain/record_payload.dart` — `parentChangeId`,
  `forkedFrom` fields.
- `frontend/lib/sync/data/snapshot_queue.dart` — stamp the parent at
  assembly.
- `frontend/lib/sync/data/sync_repository.dart` +
  `pending_snapshot_purges_table.dart` (or a widened head table) — track
  heads for all kinds.
- `frontend/lib/sync/domain/sync_engine.dart` — the pre-push check and
  inbound anomaly log.
- Registry surface from T015 — `resolveFork` per kind; notes
  implementation in `notes/`, merge-kinds re-assembly, settings pass.
- Tests: `test/sync/` engine-level fork scenarios; backend DTO test.

# Task Checklist

- [x] Pull exposes `client_change_id` (backend + frontend DTOs). Fetch-by-id
      too: the two read paths share their mappers so they cannot drift.
- [x] Head tracking `(recordId, seq, changeId)` for all kinds — in
      `record_heads`, not in the purge ledger; see `40-log.md` for why.
- [x] `parentChangeId` stamped at assembly; roots carry none; own-chain
      linearity holds.
- [x] Fork rule checked before push.
- [x] Keep-both for notes: copy with `forkedFrom`, notice, **stale branch**
      dropped; re-assemble for labels/devices; settings proceeds.
- [x] Inbound non-head-parent anomaly logged.
- [x] D1/D2 scenario test converges with both contents surviving.
- [x] `fvm flutter analyze` / `fvm flutter test` / backend tests green.

# Risks

- **Own-chain false conflicts** if the parent is stamped naively at
  assembly while earlier rows are unacked — covered by the "own queued
  change id" branch of the rule; test it explicitly.
- **The other half of that chain, which the ADR did not cover**: rows after
  the first are linear by the rule and would be *released*, pushing the
  local branch onto the account's record anyway. Resolved per record rather
  than per row; ADR-0027 gained a revision saying so, and ADR-0030 §4 a
  correction. See `40-log.md`.
- **Migration of queued rows created before this change**: they carry no
  parent. Treat parentless rows from a pre-fork build as roots (push as
  today) — there is no production data, so this is a dev-device concern
  only.
- **T015 timing**: if the registry lands with intake only, `resolveFork`
  extends it; coordinate rather than fork a second dispatch.
