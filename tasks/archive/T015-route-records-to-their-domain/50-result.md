# Commit

```text
refactor(frontend): move every record across one gateway

Sync did four domains' work. `SyncRepository` imported four feature
services, switched on the payload's kind and carried the rule about
republishing a moved label set; `SnapshotQueue` read six domain tables to
build payloads, and a sync-layer file imported `LabelEntry`. Two services
held `SettingsService` for no reason but to learn a record id.

`RecordGateway` now holds the registry and both directions. Each feature
registers one `RecordHandler` for the kind it owns: the only class in the
feature that knows a record exists. A service triggers a push with
`markDirty()` inside the transaction that wrote the change, and the payload
is assembled when the edits stop, by the domain that has it.

One behaviour changes, deliberately: a settings record naming no labels
pointer no longer republishes the label set. Nothing moved, so nothing was
stranded. Device names gain the recovery they lacked when a pointer does
move.

No wire change and no schema change.

Implements T015, absorbs T006. ADR-0023.
```

# Summary

`sync/domain/record_gateway.dart` holds `RecordGateway` and
`RecordHandler<P>`. Four handlers live in the features that own their kinds,
the four payload types moved with them, and `sync/` no longer imports a
feature service, a feature table or a feature's payload shape.

`SyncRepository` ends as data access — outbox rows, the cursor, the purge
ledger and `_forget` — with no `applyRemote` and no domain imports.
`SnapshotQueue` keeps the debounce and the durable dirty row and lost its
five `_assemble*` methods.

**298 passed / 8 skipped before, 318 / 8 after**: the same 298, plus twenty
new ones. `fvm flutter analyze` is clean.

# Changes

**New**

- `sync/domain/record_gateway.dart` — the registry, `register` / `receive` /
  `markDirty` / `flush` / `addressMoved` / `requireComposed`, the
  `requireTransaction` rail over `Transactor.inTransaction`, and
  `RecordHandler<P>` with `bind`.
- `notes/domain/note_record_handler.dart`,
  `notes/domain/labels_record_handler.dart`,
  `auth/domain/devices_record_handler.dart`,
  `settings/domain/settings_record_handler.dart`.

**Moved into the features that own them**

`note_snapshot.dart` and `labels_snapshot.dart` into `notes/domain/`,
`devices_snapshot.dart` into `auth/domain/`, `settings_snapshot.dart` into
`settings/domain/`. Contents unchanged, so no payload byte moved.
`labels_snapshot.dart` importing `label_entry.dart` is now an ordinary
intra-feature import rather than the tell it was.

**The rules that were in `sync/`, now in their handlers**

- Adopting a labels or devices record id this device did not mint.
- Republishing a set the account has moved. The labels handler had this rule
  in `SyncRepository._applySettings`; the devices handler never had it.
- Where each record lives. `LabelService` and `DeviceNameService` no longer
  hold `SettingsService`, and `SettingsService` no longer holds `RecordIds`:
  deriving the settings record id is `SettingsRecordHandler`'s, like every
  other address. No service and no repository names a record id now.
- `keepsOnlyNewestVersion` is off `RecordKind`, which is a wire name and
  nothing else. Both readers ask the gateway.

**Assembly**

Every `SnapshotQueue.schedule*` call site became `markDirty`. The four
services gained the read the queue used to do for them — `NoteService.snapshot`,
`LabelService.snapshot`, `SettingsService.snapshot`, and
`DeviceNameService.snapshot`, which already existed and was duplicated in the
queue (`T006`). `NoteRepository.snapshot` and `DocumentRepository.loadDocument`
are the two reads that moved out of `SnapshotQueue` into the layer allowed to
have them.

**Composition**

Each module builds its handlers, registers them, and holds the closures that
unbind them for its `dispose`; `NotesModule` does it twice because it builds
two services. `app.dart` builds the gateway before the modules and calls
`requireComposed()` after them.

**Rewired**

`SyncEngine` takes the gateway instead of `SettingsService` and asks it for
bootstrap's two addresses. `SyncModule` passes it through. `SyncRepository`
takes only the database and the device id.

# Tests

`test/sync/moved_pointer_republish_test.dart` — six tests. Five were written
against the old code and watched pass before the rule moved, as the prompt
required; the sixth is the behaviour change and failed against the old
predicate for exactly the reason it names. They cover: a moved pointer
republishes to the new id, once per divergence, and not for an unchanged
pointer, an absent pointer, or a device with nothing of its own — and the
devices recovery that never existed.

`test/sync/record_gateway_test.dart` — fourteen. A record of each kind
round-trips both ways; the pushed devices payload carries names and nothing
else (`T006`); `markDirty` outside a transaction is refused and leaves
nothing behind, not even a minted pointer; a second registration for a kind
and a second binding for a handler are both refused; a missing registration
and a missing binding each fail `requireComposed`, naming the kind; a record
no handler claims names `B003`.

Coalescing, the dirty-row replay and the rollback rule were already pinned in
`snapshot_queue_test.dart` and `note_service_test.dart` and still are — the
risk the plan named most loudly. `test/support/test_services.dart` registers
and binds the four handlers the way the modules do, so the ten test files
built on it drive the app's real composition.

# Documentation

`frontend/doc/architecture.md` — the figure's "decided, not shipped" note is
gone, and the sync section now describes addressing, the three things that
follow from a record arriving, and the startup assert. The service-layer
section names the handler as a slice's fourth part, and the persistence and
testing notes were corrected.

ADR-0023 goes `unbuilt → built`, in the file and in the index. Four ADRs
carry factual corrections where this change made a sentence about the code
false: 0016 (`SnapshotQueue.schedule*` → `RecordGateway.markDirty`), 0017
(`SyncRepository.applyRemote` registering labels on arrival), 0018 (the
republish's mechanism, and devices getting it too), and a revision on 0024
noting that its decision 1 — apply is atomic per record — now holds, because
`receive` runs the whole apply in one transaction. No decision changed.

# Follow-up

- **`sync/` still imports `auth`'s `Session` and `Keyring`** — in
  `sync_module.dart`, `record_ids.dart` and `sync_codec.dart`. Those are the
  session and the account's keys rather than a record shape, and no ADR names
  them as a fault, so the "no feature import" criterion is met for the record
  path and not literally for the folder. Worth a decision either way rather
  than a silent tick.
- **`LabelService.purge` still marks note records dirty.** `T005`'s, left
  alone on purpose; the note handler was not pulled into `LabelService`.
- **The entry has room for the three members due on it and none of them
  built**: `resolveFork` (`B010`), the generation decoders (`F042`), the
  severity of a held row (`F043`). `B003`'s quarantine replaces the
  `StateError` in `RecordGateway._handlerFor`, which names it.
- **`SyncRepository.deviceId`** is still carried and still read by nobody.
  It was out of scope here.
