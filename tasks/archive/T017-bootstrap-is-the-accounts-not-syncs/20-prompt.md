# Execution Prompt

Read `10-description.md`, then ADR-0018's bootstrap section and ADR-0023.
The design was argued to conclusion with the user and is not yours to
reopen — in particular the order is written out rather than derived, the
attribute goes on the handler and not on `RecordKind`, and sync keeps the
trigger because it is the only layer that knows there is connectivity.

Order:

1. `RecordFetch`, and the abstract members on `RecordHandler`. Every handler
   answers; make `knownAddress()` abstract in the same pass so a kind that
   says it is fetched early cannot silently answer null by default.
2. `RecordGateway.addressesFor`, replacing `knownAddressOf`, plus the
   entry-point check in `requireComposed`.
3. `BeforeFirstPull` in `sync/domain/`, and `AccountBootstrap` beside
   `app.dart`.
4. `SyncEngine` loses `_bootstrap` and gains the trigger.

Do not add a phase, a priority number or a second bool. Two steps is what
the pointer map has; a third would be a new decision.

`fvm flutter analyze` clean, `fvm flutter test` green, and the component doc
plus both ADRs updated in the same pass.
