# Execution Prompt

Read `10-description.md` and `T017`'s. This is the same fault in a second
place and reuses what `T017` built; do not add a new declaration for it.

`receive` snapshots addresses before the apply and compares after, guarded on
the applied handler's `fetchedWhen` being `accountEntryPoint`. Collect the
snapshot as a map keyed by kind with the nulls dropped, so "a kind that had
no address" is absent rather than null and the first-sighting case needs no
special predicate.

Then delete `SettingsRecordHandler.applyRecord`, its `_reportMove`, and the
`SettingsService` it held for them, and make `RecordGateway.addressMoved`
private.

The five tests in `test/sync/moved_pointer_republish_test.dart` already drive
`gateway.receive`. They must pass **untouched** — that is the proof this is a
move and not a behaviour change. Add one: a note record arriving cannot move
an address.

`fvm flutter analyze` clean, `fvm flutter test` green, both ADRs and the
component doc updated in the same pass.
