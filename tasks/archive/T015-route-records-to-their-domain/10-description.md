# Move every record across one gateway, in both directions

# Abstract

Sync performs four domains' work, and the queue reads their tables

# Context

Inbound, `SyncRepository` imports four feature services, switches on the
payload's kind, and carries `_applyLabels`, `_applySettings` and
`_applyDevices` itself. Outbound is the same fault with a worse symptom:
`SnapshotQueue` selects from six domain tables to build payloads, and
`sync/domain/labels_snapshot.dart` imports `notes/domain/label_entry.dart` —
the sync layer carrying the shape of a label.

The coupling reaches back the other way too. `LabelService` and
`DeviceNameService` hold `SettingsService` for exactly one reason: the
queue's API wants a record id, and the pointers are where one is found.
Three call sites in `lib/`, all of them addressing, none of them domain
logic. `T016` moved that coupling up a layer without removing it — same
count, same reason — so it is still entirely this task's to close.

The clearest thing to move is not a method but a rule. A settings record
naming a different `labelsRecordId` means the local label set has to be
republished, or the device that lost the settings race strands every label
it created under an id nobody reads. Nothing about that is settings-shaped;
it lives in `_applySettings` because that is where the switch happens to be.

## The decision

Settled in [ADR-0023](../../../adr/0023-records-route-to-their-domain.md),
rewritten on 2026-08-10 to cover both directions. This task implements it
and does not reopen it. In particular the settings **pointer map stays** —
removing it was considered and rejected, because prioritised bootstrap is
built on it.

`RecordGateway` holds the registry and both directions. Each feature
registers one `RecordHandler` for its kind: the only class in that feature
which knows a record exists, and the only thing holding anything from
`sync/`. A service triggers a push with `markDirty()` inside the transaction
that wrote the change; the payload is assembled later, when the edits stop.

## Settled earlier, and carried forward

These were argued during preparation and are recorded so they are not
reopened by whoever executes.

- **The vocabulary is `record` and `snapshot`.** `Message` was proposed as
  the envelope and rejected: as sketched it held an id and a payload, which
  is what `RemoteSnapshot` and `QueuedSnapshot` already are, and the bus
  metaphor carries semantics this system does not have. A bus delivers
  events — facts about the past, consumed once, often fanned out. Sync
  delivers the current state of a record, applied idempotently, order
  sensitive within one record, replayed after a hold. Someone reasoning
  from bus intuitions would expect a dead-letter queue replaying
  independent messages, where
  [ADR-0024](../../../adr/0024-unapplicable-records-are-quarantined.md)
  freezes a *record* and holds its whole chain. The wrong metaphor costs
  more than the missing one.
- **The routing key must never become a wire field outside the payload.**
  Tagging an outbound record with its kind is fine client-side and is
  exactly the discriminator [ADR-0012](../../../adr/0012-blind-append-only-log.md)
  and [ADR-0018](../../../adr/0018-records-on-the-wire.md) exist to
  prevent: a server that can tell records apart knows the shape of the data
  model even though every payload is opaque. The tag already exists
  *inside* the encrypted payload, as `kind`. Neither table's local `kind`
  column is sent.
- **One handler per kind, one binding per handler**, because
  [ADR-0024](../../../adr/0024-unapplicable-records-are-quarantined.md)
  requires applying one record to be one transaction. Two owners for a kind
  means two writes, and the atomicity guarantee would have to coordinate
  across them.
- **The registry is called `RecordGateway`**, chosen over `RecordRouter`
  because it owns both directions and is the features' whole handle on
  sync. `Transceiver` was considered and dropped as sitting oddly beside
  `SyncTransport`.

## Why now

Three later decisions hang a per-kind surface off that handler —
`resolveFork` (`B010`), the supported payload generations (`F042`), the
severity of a held row (`F043`) — and `B003`'s quarantine ledger needs the
seam to sit below it. None of them can start until the handler exists.

`T016` is done, and answered who calls `markDirty()`: the service. It also
left the two things this task builds on — `Transactor.inTransaction`, the
zone marker that lets `markDirty` refuse to run outside a transaction, and
one service per kind to bind `apply` and `assemble` on.

## What this task is not

`markDirty` is a trigger, never a payload
([ADR-0016](../../../adr/0016-snapshot-cadence-and-retention.md)). Handing
the payload in at the call site would serialise the whole label set on every
rename and leave the dirty row with nothing to recover from. Assembly stays
lazy; only its owner changes.

# Goal

One gateway carries every record in both directions. `sync/` holds no
feature import, no per-kind method and no feature's payload shape. The
labels rule, record addressing and payload assembly live in the handler that
owns the kind.

# Acceptance Criteria

- `RecordGateway` in `sync/domain/`: `register`, `receive`, `markDirty`, and
  a composition assert. Registering a kind twice is an error at
  registration, not a silent overwrite.
- **The assert covers two things** — every `RecordKind` has a handler, and
  every handler has a binding — so neither failure waits for the first
  record of that kind.
- `RecordHandler<P>` per kind, in its own feature, implementing `kind`,
  `addressOf`, `payloadToJson`, `jsonToPayload` and
  `keepsOnlyNewestVersion`; `apply` and `assemble` are bound in one call.
  **The module holds the unbind closure and calls it in `dispose`** — after
  `T016` no service has a lifetime of its own, and a module disposes what
  its constructor built (`core/module.dart`). Do not give a service a
  `dispose()` for this.
- `keepsOnlyNewestVersion` moves off `RecordKind`, which becomes a pure wire
  name. `RecordKind` itself stays an enum in `sync/`.
- The four snapshot types move into the features that own them; `sync/`
  keeps the envelope and imports no feature code.
- `SyncRepository` ends as data access — outbox rows, cursor, purge ledger,
  `_forget` — with no `applyRemote`.
- `SnapshotQueue` keeps the debounce and the durable dirty row and loses its
  five `_assemble*` methods and its two feature imports (`label_rows.dart`,
  `settings_table.dart`).
- `markDirty` refuses to run outside a transaction, read from
  `Transactor.inTransaction` (`core/transactor.dart`, built by `T016`).
- No service and no repository names a record id; `LabelService` and
  `DeviceNameService` no longer hold `SettingsService`.
- A moved pointer republishes: the settings handler reports the move, the
  gateway tells the handler that owns that address, and that handler
  republishes. **Devices gets the same recovery**, which it lacks today.
- The republish fires once per divergence, and **not** when the incoming
  snapshot names no pointer at all — today it does, though the apply keeps
  this device's own pointer in that case. Deliberate behaviour change, and
  the only one in this task.
- A record whose kind has no handler fails loudly with `B003` named beside
  it; quarantining it is `B003`'s work, not this task's.
- No wire change and no schema change.
- Tests: a record of each kind round-trips both ways; a second registration
  for one kind fails; a missing registration and a missing binding both fail
  at composition; `markDirty` outside a transaction fails; a burst of edits
  still coalesces into one record; a dirty row left by a dead process is
  assembled at the next launch; the labels republish fires once per
  divergence and not on an absent pointer; devices republishes too; the
  pushed devices payload is unchanged (carried from `T006`).
- `fvm flutter analyze` clean, `fvm flutter test` green, and
  `frontend/doc/architecture.md` describes the gateway as built — the
  diagram and the two flow descriptions are already there, marked as
  decided rather than shipped.

# Evidence

- `doc/adr/0023-records-route-to-their-domain.md` — the decision, both
  directions.
- `doc/adr/0016-snapshot-cadence-and-retention.md` — its 2026-08-10
  revision: why assembly stays lazy and who owns the transaction.
- `doc/adr/0018-records-on-the-wire.md` — its 2026-08-10 revision: the
  republish's owner, and payload types moving into their features.
- `frontend/lib/sync/data/sync_repository.dart:12-15,118-145` — the four
  feature imports and the dispatch.
- `frontend/lib/sync/data/sync_repository.dart:183-189` — `_applySettings`
  holding the labels rule, including the predicate this task corrects.
- `frontend/lib/sync/data/snapshot_queue.dart:194-300` — `_assemble` and the
  five assemblers reading domain tables. Its comment at `190-193` still
  calls the outgoing direction "`T015`'s open question"; ADR-0023's rewrite
  settled it, and the comment goes when the method does.
- `frontend/lib/notes/domain/label_service.dart:170,219` and
  `frontend/lib/auth/domain/device_name_service.dart:54` — every pointer
  read in feature code, all three feeding the queue.
- Every `SnapshotQueue.schedule*` call, which is what `markDirty` replaces:
  `note_service.dart:70,165,196`, `label_service.dart:170,219,228`,
  `settings_service.dart:114,156`, `device_name_service.dart:54`.
  `note_service.dart:174` and `sync_module.dart:169` call `flush`/`flushAll`
  and are cadence, not scheduling — they stay.
- `frontend/lib/sync/domain/record_kind.dart:28` —
  `keepsOnlyNewestVersion`, read at `sync_repository.dart:142` and
  `sync_engine.dart:145`; both move to the handler.
- `frontend/doc/record-gateway.svg` — the shape, drawn.
- `doc/roadmap/tasks/T004-note-repository-apply-remote/` — the precursor:
  every kind already delegates to the feature that owns it, so what is left
  here is the dispatch, the imports and the rules.
- `doc/roadmap/tasks/T016-services-own-the-write-path/50-result.md` — the
  other precursor, and what it did *not* do: the settings coupling moved up
  a layer rather than going away.
- `T006` — absorbed: the duplicated devices assembler stops existing.
- `40-log.md` — the design argument, including what was proposed and
  rejected on the way.
