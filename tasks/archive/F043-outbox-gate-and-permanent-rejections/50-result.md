# Result

## Commit

```text
feat(sync): gate the outbox and refuse a push per record

A record the server will never accept used to refuse the whole request,
so one poison row replayed the identical batch every five seconds and no
other record was ever delivered. The server now groups a batch by record,
stores every group it can and names the ones it refused; the client gates
its outbox, holding a record's rows under a typed reason and delivering
the rest.

Implements ADR-0028, and the per-record push contract ADR-0012 states.
```

## Summary

Two halves that merge independently. The server's answer is additive — a
client that ignores `rejected` behaves exactly as it does today — and the
gate is client-only.

**Server.** `push` walks the batch once in request order and steps over
every snapshot of a record that has any invalid snapshot in it, so a record
is refused whole (a version chain is never half stored) and every other
record is stored. The answer is a 200 carrying
`rejected: [{client_change_id, field, reason}]`; `seq_by_client_change_id`,
`first_seq` and `last_seq` describe the stored snapshots only. Snapshot
validation moved out of `@Valid` at the binding edge — it can refuse a
request or nothing — into `SyncService`, with the constants and their
reasoning left in `SyncDtos.kt` so there is one definition.

**Client.** `SyncEngine._gate` runs between the pull and the push, reads
the whole outbox and answers per record: release the record's rows, or hold
them under `conflict`, `rejected-permanently`, `frozen-by-inbound-hold` or
`needs-a-newer-writer`. Three of those are recomputed from their causes on
every pass, so a hold that cleared releases its rows without anything
having to remember it; `rejected-permanently` waits for a newer version of
the record to be delivered (supersede) or for a retry that re-assembles it
from the domain tables. `forgetDelivered` now takes only the rows the ack
named. Held depth and a payload-free detail list are readable on
`SyncModule` for `F001`.

## Changes

**Backend**

- `sync/dto/SyncDtos.kt` — validation annotations off `SnapshotDto`,
  constants made visible with their reasoning intact, `RejectedSnapshotDto`
  and four reason codes added, `PushResponse.rejected`.
- `sync/SyncService.kt` — `refusedRecords` groups by `record_id` and names
  every snapshot of a refused record (a snapshot that is valid on its own
  says `record_group_refused` and carries no `field`); `store` is the
  per-snapshot append; `fault()` is the validation, shape only, never
  content.
- `sync/SyncController.kt` — `@Valid` off push, with a KDoc saying why it is
  the one endpoint without it.
- `tool/smoke_test.py` — the oversize check follows the new shape, and a new
  section pushes a mixed batch and asserts a sibling sees the stored record
  and not the refused one.

**Frontend**

- `sync/domain/outbox_hold.dart` *(new)* — the four reasons, what clears
  each, and `OutboxHoldDetail`, which has no field that could carry a
  payload.
- `sync/domain/sync_failure.dart` *(new)* — `classifySyncFailure`: one
  definition of the permanent/temporary axis, asked by the engine to decide
  whether to hold and by the scheduler to decide what to report.
- `sync/data/record_snapshots_table.dart` — `hold_reason` (null while the
  row may go out) and `error_type`.
- `sync/data/sync_repository.dart` — `queuedSnapshots` returns unheld rows
  only, plus `outboxRows`, `holdRows`, `releaseRows`, `discardSuperseded`,
  `discardHeldRows`, `heldRowCount`, `heldRowDetails`.
- `sync/domain/sync_engine.dart` — `_gate`, `_passGate`, `_holdFor`,
  `_deliver` and `_holdRejected` replace `_released`/`_frozenRecords`; the
  ack's named rows are what `forgetDelivered` takes; a delivered row
  supersedes the record's held ones.
- `sync/domain/sync_transport.dart`, `data/dto/sync_dtos.dart`,
  `domain/http_sync_transport.dart` — `rejected` on the ack.
- `sync/domain/sync_scheduler.dart`, `domain/sync_outcome.dart` —
  `SyncRejected` and `SyncUpdateRequired`; temporary failures report exactly
  as before.
- `sync/data/snapshot_queue.dart` — `resumeScheduled` fails one row at a
  time.
- `sync/sync_module.dart` — `heldOutboxDepth`, `heldOutboxRows`,
  `retryHeldRecord`.
- `auth/presentation/account_screen.dart` — the two new outcomes get
  sentences.

## Tests

- **Backend** `./gradlew test` green. `SyncApiTest` gained: a refused record
  leaves every other record of the batch stored and pullable by a sibling; a
  refused record keeps its whole chain out, including the version that would
  pass alone; a multi-snapshot batch receives its sequences in request order,
  with another record interleaved between two versions of one; a replayed
  partly-refused push stores and allocates nothing new; an empty snapshot is
  refused. The two cases that asserted 400 now assert 200 with the refusal
  named.
- **Frontend** `fvm flutter analyze` clean, `fvm flutter test` green.
  `test/sync/outbox_gate_test.dart` *(new, 15 cases)* covers partial
  rejection, each of the four reasons holding, a hold releasing when its
  cause goes, supersede, a whole-request refusal holding the batch, a 426 and
  a 503 blaming no row, a purged record taking its held rows, and the
  readable detail carrying no payload. `sync_scheduler_test` covers the new
  outcomes and that a 5xx still reports as before; `snapshot_queue_test`
  covers one unrecoverable row leaving the rest recovered.
- **Live stack** `docker compose up --build -d`, then `smoke_test.py` 56/56
  and the 8 cross-boundary tests in `frontend/test/integration` green
  against the real backend — the real client on the new contract.

Three existing tests failed and were right to. Two fake servers answered a
push with an empty `seq_by_client_change_id`, which the client now reads as
"nothing was stored"; they echo a sequence per snapshot, as the backend
does. The third asserted a frozen note's row was still *queued*; it is held
now, and the test says so by name.

## Documentation

- `doc/adr/0028-outbox-gate.md` — status `built`; a revision recording the
  fourth reason and why it is not a fourth cause of the third, that three
  reasons are recomputed and one is not, where the failure axis lives, and
  the whole-request fallback.
- `doc/adr/0012-blind-append-only-log.md` — status `built`; a revision on
  the response shape and on order preservation being exact rather than
  per-group.
- `doc/adr/0026-payload-format-versioning.md` — a revision naming the
  read-only rung's outbox freeze `needs-a-newer-writer`.
- `doc/adr/0029-api-version-negotiation.md` — a revision saying which half
  of §4 exists and which is still `F044`.
- `doc/adr/README.md`, `doc/architecture.md`, `frontend/doc/architecture.md`,
  `backend/doc/architecture.md` — the gate, the four reasons, the push
  contract, the classifier split, the `@Valid` note and the outbox's status
  column.

## Follow-up

- **`F001` has its inputs and nothing shows them.** `heldOutboxDepth`,
  `heldOutboxRows` and `retryHeldRecord` exist; no screen says an edit is
  waiting or offers the retry.
- **`F044` owns the rest of the 426.** The classifier names it and blames no
  row; the header, the floor, the `/server/info` preflight and halting sync
  are that task's.
- **The client keeps one schema version**, so the two columns joined the
  initial schema rather than arriving in a migration — the same call
  `AppDatabase` documents and `B003` made. The first real installation is
  what changes that, for every table at once.
