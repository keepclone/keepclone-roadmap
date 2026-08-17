# Analysis

The seam four later tasks hang off (`B003`, `B010`, `F042`, `F043`), so its
one structural requirement is a per-kind entry with room to grow. The
routing itself is mechanical in both directions — `T004` already pushed each
apply into a domain, and `T016` already put a service in front of it — but
the outbound half lands on the debounce and the `scheduled_snapshots`
recovery, which is where a mistake costs an edit rather than a test.

# Implementation Strategy

Gateway and handler type first, then handlers and the snapshot types they
carry with them, then intake (which deletes the switch), then assembly
(which empties `SnapshotQueue`), then addressing (which frees two services
of `SettingsService`). Each step compiles and stays green; the moved-pointer
rule is pinned by a test before it moves.

Addressing is deliberately last: it is the step with the fewest callers and
the most ways to be wrong, and by then everything else it touches has
settled.

# Files to Modify

- new `frontend/lib/sync/domain/record_gateway.dart` — gateway, handler,
  the two-part assert.
- new `<feature>/domain/<x>_record_handler.dart` ×4.
- moved: `sync/domain/{note,labels,settings,devices}_snapshot.dart` into
  their features.
- `sync/data/sync_repository.dart` — `applyRemote` and four imports go.
- `sync/data/snapshot_queue.dart` — five assemblers and two feature-table
  imports go; the debounce, the dirty row and `_ownZone` stay.
- `sync/domain/{record_kind,sync_engine}.dart` —
  `keepsOnlyNewestVersion` moves to the handler.
- the four services (bind), and the three modules that build them —
  `settings_module.dart`, `notes_module.dart` (two handlers),
  `auth_module.dart` — plus `app.dart` (assert).
- `notes/domain/label_service.dart`,
  `auth/domain/device_name_service.dart` — `SettingsService` dropped.
- `frontend/doc/architecture.md` — the figure's note flips to built, and the
  "The service layer" section gains the handler as the feature's fourth
  part.
- `test/support/test_services.dart` — the shared wiring ten test files use;
  handlers have to be registered there too.
- `test/sync/` plus each feature's tests (`note_service_test.dart`,
  `label_service_test.dart`, `device_name_service_test.dart`,
  `note_document_test.dart`, `recovery_kit_flag_test.dart`).

# Task Checklist

- [x] Gateway, handler entry, double registration errors, assert covers
      registration *and* binding.
- [x] A handler per kind in its feature; snapshot types moved with them;
      `sync/` imports no feature code.
- [x] Intake routed; `SyncRepository` is data access only.
- [x] Assembly moved; `SnapshotQueue` keeps cadence and durability only.
- [x] `markDirty` refuses to run outside a transaction.
- [x] Addressing in the handler; two services drop `SettingsService`.
- [x] Republish: pinned before the move, once per divergence, none on an
      absent pointer, and devices covered too.
- [x] `fvm flutter analyze` / `fvm flutter test` green; component doc
      updated.

# What the plan did not foresee

Recorded during execution, because each one changed a file the plan did not
list.

- **The gateway and the queue need each other**, so one of the two has to be
  built first. `RecordGateway`'s constructor takes the queue and tells it how
  to assemble; the alternative was a half-wired queue that fails at the first
  flush instead of at startup.
- **`receive` opens the transaction.** `ADR-0024` requires applying one
  record to be one transaction, and the republish is a write that has to
  commit with the settings record that caused it. Nothing else could own that
  boundary.
- **The engine keeps the tombstone branch and the purge ledger**, which the
  plan implied would move with `applyRemote`. Both are the sync layer's own
  bookkeeping, and the ledger is written from the push side too.
- **`SyncEngine` had a fifth feature import** the plan did not name:
  `SettingsService`, for bootstrap's two addresses. `RecordHandler.knownAddress`
  answers them instead, which is what finally left `sync/` with no feature
  service at all.
- **`SettingsService.settingsRecordId` was a service naming a record id**, so
  deriving it moved to `SettingsRecordHandler` with every other address.
- **`NoteRepository` and `DocumentRepository` gained one read each**
  (`snapshot`, `loadDocument`), because the assembler `SnapshotQueue` lost
  read their tables directly and a service may not.

# Risks

- **The outbound move lands on B002's recovery machinery.** Coalescing and
  the dirty-row replay are both easy to break silently. Pin them with tests
  that exist before the move: a burst becomes one record, and a dirty row
  left behind is assembled at the next launch.
- **`SnapshotQueue`'s zone trap.** Timers must keep being created in the
  queue's own zone or a debounce armed inside a transaction fires into a
  committed one.
- **The republish is unpinned today.** Nothing references
  `scheduleFullPush` in `test/`. Write the test first, against current
  behaviour.
- **Scope pull from the later tasks.** `B010`, `F042` and `F043` all want
  members on the entry. The contract is room for them, not three
  implemented surfaces.
- **Two moves in one task.** If the outbound half turns out to be larger
  than it reads, stop after intake and addressing, log why, and let
  assembly be its own task — the seam is what the four dependants need, and
  it exists after step 3.
- **`LabelService.purge` queues *note* records**, so the labels handler
  would inherit a cross-domain reach. That is `T005`'s to close, not this
  task's; leave it and do not let it pull the note handler into
  `LabelService`.
