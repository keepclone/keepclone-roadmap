# Analysis

Two sides, and the server side is the one that changes a contract: push
becomes atomic per record rather than per request (ADR-0012's 2026-08-09
revision). Land the server first — the new response field is additive and
an old client ignoring `rejected` behaves exactly as it does today, so the
two halves can merge independently.

B010 lands the fork check inline; this task lifts it into the gate and
adds the other two reasons. Server push atomicity and the account lock are
unchanged; what changes is the granularity of what gets refused.

# Implementation Strategy

Server: validation into the service, then grouping, then the response
field, each with its tests. Client: schema first (status column,
migration), then the gate step, then the classifier axis, then recovery
and observability. Each step lands green on its own.

# Files to Modify

Backend:

- `sync/dto/SyncDtos.kt` — `@Valid` off the list; constants stay;
  `PushResponse.rejected`.
- `sync/SyncService.kt` — explicit validation, grouping, per-group append.
- `sync/SyncApiTest.kt` — the four new cases.

Frontend:

- `sync/data/record_snapshots_table.dart` + migration — status column.
- `sync/data/sync_repository.dart` — queued-only reads, hold/release/
  supersede writes, held-depth read path.
- `sync/domain/sync_engine.dart` — the gate step; `rejected` handling;
  `forgetDelivered` on acknowledged rows only.
- `sync/domain/sync_scheduler.dart` — permanent axis, 426 outcome.
- `sync/data/snapshot_queue.dart` — `resumeScheduled` per-row isolation.
- `test/sync/` — partial-rejection, per-reason, supersede, isolation.

# Changed During Execution

Three things, each recorded in `40-log.md` with its reasoning:

- **A fourth reason, `needs-a-newer-writer`** (ADR-0026's read-only rung),
  decided with the user. The plan assumed the three ADR-0028 named.
- **No migration.** The client keeps one schema version deliberately
  (`AppDatabase.schemaVersion`, matching the backend's single
  `V1__init.sql`), so the columns join the initial schema as `B003`'s
  quarantine table did.
- **Grouping does not reorder, at all.** The plan preserved first-appearance
  order of groups; the batch is instead walked once in request order with
  refused records stepped over, which keeps ADR-0012's "sequences in the
  order the request lists them" exactly true for an interleaved batch.

# Task Checklist

- [ ] Validation moves into `SyncService.push`, covered by tests.
- [ ] Grouping by `recordId`; a bad group is skipped whole, the rest
      stored.
- [ ] `rejected` in `PushResponse`; 200 on partial success.
- [ ] Backend tests: mixed batch (one record rejected, rest stored and
      pullable); whole chain excluded; request order → seq order; replay
      across a rejected group.
- [ ] Outbox status column; queued-only batch assembly.
- [ ] Gate step with the three reasons; B010's check moves in.
- [ ] `rejected` rows held; `forgetDelivered` only acknowledged rows.
- [ ] Classifier: permanent vs temporary vs update-required.
- [ ] Supersede-discard, retry-rebuild, sanitized report detail.
- [ ] `resumeScheduled` survives one bad row; held depth readable.
- [ ] `fvm flutter analyze` / `fvm flutter test` / backend suite green.

# Risks

- **Losing declarative validation.** Moving off `@Valid` means the
  constants can drift from what is enforced; keep them in `SyncDtos.kt`
  with their reasoning and have the service import them, so there is one
  definition and the ADR-0018/T003 argumentation stays where readers look
  for it.
- **Grouping must not reorder.** Preserve first-appearance order of groups
  and order within each; the request-order test pins it.
- **Double bookkeeping with B003.** The gate reads B003's ledger, it does
  not copy it.
- **`_forget` interplay** (U002): purging a note must still remove its
  held rows — extend the existing test.
- **An old client meeting `rejected`** ignores the field and re-pushes the
  rejected rows forever, which is exactly today's behaviour — no
  regression, and F044's floor is the lever if it ever matters.
