# Analysis

Subtractive. The reaction, the predicate and the tests all exist and are
right; what changes is which object notices. The only new code is a snapshot
of addresses and a comparison, both of which the gateway can already express
because it holds the registry.

# Implementation Strategy

Gateway first — it can carry both mechanisms at once — then delete the
handler's, which is what makes the tests meaningful: they pass before and
after without being edited.

# Files to Modify

- `sync/domain/record_gateway.dart` — `_knownAddresses`, `_reportMovedAddresses`,
  the guard in `receive`; `addressMoved` goes.
- `sync/domain/record_handler.dart` — the public `gateway` getter goes with
  it, leaving `markDirty` as the handler's whole reach back.
- `settings/domain/settings_record_handler.dart` — the override, `_reportMove`
  and `SettingsService` go.
- `settings/settings_module.dart`, `test/support/test_services.dart` — one
  constructor argument fewer.
- `test/sync/moved_pointer_republish_test.dart` — one test added, none
  changed.
- `frontend/doc/architecture.md`, `doc/adr/0018`, `doc/adr/0023`.

# Task Checklist

- [x] Detection in the gateway, guarded on the entry point.
- [x] Settings handler loses the override and `SettingsService`.
- [x] `addressMoved` private; the handler's `gateway` getter gone.
- [x] The five existing tests pass untouched; one added.
- [x] `fvm flutter analyze` / `fvm flutter test` green; docs and ADRs updated.

# Risks

- **The guard is what keeps this cheap.** Without it every arriving note
  reads four addresses twice, on the bulk-pull path. The guard is one enum
  comparison and a test names it.
- **The first-sighting case is easy to reintroduce as a bug.** Keeping the
  snapshot free of nulls is what makes it fall out rather than be checked.
- **Losing the local reason.** A reader of `SettingsRecordHandler` no longer
  sees that applying it can trigger a republish. The class doc says so, and
  says why it is not written there.
