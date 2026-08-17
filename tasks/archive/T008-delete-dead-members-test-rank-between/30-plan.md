# Analysis

Position 18 of 34 in the v1 execution order.

Removes the last ADR-0012 leftover and gives ADR-0015's rank primitive the
test it never had, before v4 builds ordering on top of it.

`SyncRepository.deviceId` is stored and never read. Following it upwards,
`App.deviceId` exists for nothing else, so the field, the constructor
parameter and main.dart's argument all go with it. `AuthService` takes the
device id straight from main.dart, so `_loadOrCreateDeviceId` and the
`device_id` key-value row stay exactly as they are - enrolment still sends
the value.

`DeviceNameRepository.watchNames` is not dead: `DeviceNameService.watchNames`
calls it, and that is the stream form of the `names()` `devices_screen.dart`
already reads once. It stays (see `10-description.md`).

`rankBetween` has a precondition worth honouring in the test: neither bound
may end in `a`. Ranks produced by the function itself never do, so a
generator that builds its corpus by repeated insertion stays inside the
contract without special-casing.

# Implementation Strategy

Two independent halves; do the deletion first so the test run at the end
covers both.

1. Delete the field, then follow the compiler up: `SyncRepository`, `App`,
   `main.dart`, then the four test construction sites.
2. Add `test/core/rank_between_test.dart` as an ordinary VM test with
   `package:test` and `package:checks`, seeded `Random` for the generated
   cases.

Nothing here changes behaviour, so no ADR or architecture doc changes -
ADR-0012 already says the log carries no device id.

# Files to Modify

| File | Change |
| --- | --- |
| `frontend/lib/sync/data/sync_repository.dart` | drop the `deviceId` parameter and field |
| `frontend/lib/app.dart` | drop `App.deviceId`; construct `SyncRepository(widget.database)` |
| `frontend/lib/main.dart` | drop the `deviceId:` argument to `App` |
| `frontend/test/app_test.dart` | drop the `deviceId:` argument to `App` (keep `AuthService`'s) |
| `frontend/test/support/test_harness.dart` | `SyncRepository(database)` |
| `frontend/test/sync/sync_module_test.dart` | `SyncRepository(database)` |
| `frontend/test/sync/sync_engine_test.dart` | `SyncRepository(database)` |
| `frontend/test/integration/live_backend_sync_test.dart` | `SyncRepository(database)` |
| `frontend/lib/core/util/rank_between.dart` | refuse a bound ending in 'a'; correct the doc comment |
| `frontend/test/core/rank_between_test.dart` | new property test |

# Task Checklist

- [ ] Delete `SyncRepository.deviceId` and every argument that fed it,
      down to the test construction sites.
- [ ] Leave the device id itself intact: `_loadOrCreateDeviceId`, the
      `device_id` row and `AuthService`'s enrolment argument.
- [ ] Keep watchNames on repository and service, trash/restore/watchTrash
      and `KeyringVault.withPassphrase` / `withoutPassphrase`.
- [ ] Add a property test for `rankBetween`: strictly between its bounds,
      repeated insertion at one position, and both boundary cases.
- [ ] Make `rankBetween` throw `ArgumentError` for a bound ending in 'a',
      and correct the doc comment that broke its own precondition.
- [ ] Run `fvm flutter analyze` and `fvm flutter test`.

# Risks

- Low. The deletion is compiler-checked, and `live_backend_sync_test.dart`
  keeps its own `deviceId` for enrolment, so only the `SyncRepository`
  argument goes there.
- A generated test can fail on a case nobody can reproduce. Fix the seed and
  report the failing pair in the assertion message.
