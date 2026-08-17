# Result — F025 Settings screen

## Commit

```text
feat(settings): give the three constants a screen

The trash window and the snapshot cadence become fields on the settings
record and sync with the account; the light/dark override is device-local
and survives sign-out. The drawer's Settings tile opens the screen.

ADR-0013 and ADR-0016 record the two as settings rather than constants,
and ADR-0027 §3 gets the revisit its own text asked for.
```

## Summary

Three values that existed only as constructor defaults are now settings.

- **Trash window** — 7 days by default, 14 or 30. On the settings record, so
  it is the account's. `NoteService` reads it when a purge runs instead of
  holding what it was built with.
- **Snapshot cadence** — 5 seconds by default, 2/10/30. Also on the settings
  record. It is `SnapshotQueue`'s debounce, *not* `SyncModule`'s poll.
- **Theme** — system, light or dark. Device-local: in `key_value`, in no
  payload, exempt from `clearAccountData`, and `MaterialApp.themeMode`
  follows it without a restart.

The settings record stays lazily written: reading a setting returns a default
over a missing row, and choosing the value already in force writes nothing —
so an account that has only looked at this screen still has no settings row
and nothing to push (`doc/security.md`).

Shortening the trash window asks first, naming how many trashed notes the
shorter window has already expired. Cancelling writes nothing.

## Changes

**The account's two settings**
- `settings/data/settings_table.dart` — `trashWindowDays`,
  `snapshotCadenceSeconds`, both nullable: null is "never set", so the
  default stays the client's to move.
- `settings/data/settings_repository.dart` — the two new store parameters
  with absent-means-unchanged semantics, plus `watchSnapshot()`.
- `settings/domain/settings_snapshot.dart` — `trash_window_days` and
  `snapshot_cadence_seconds` on the wire, omitted when unset. Additive, so
  `payloadGeneration` stays 1 (ADR-0026).
- `settings/domain/client_settings.dart` — **new**: the value object, the
  defaults, and the closed sets of choices.
- `settings/domain/settings_service.dart` — `current`, `watch()`,
  `setTrashWindow`, `setSnapshotCadence`, `dispose()`, and an `applyRemote`
  that merges explicitly and carries absent fields.
- `settings/domain/settings_record_handler.dart` — the two fields on
  `payloadFields`, and `resolveFork`'s reasoning replaced with the one that
  is now true.

**The device's own preference**
- `settings/data/device_preferences.dart` — **new**: the theme over
  `key_value`.
- `core/database/key_value_table.dart` — `themeModeKey`, and
  `deviceScopedKeys` as the set `clearAccountData` keeps.
- `database/app_database.dart` — keeps that set rather than the device id
  alone.

**Delivery**
- `sync/data/snapshot_queue.dart` — `debounceWith(Duration Function())`,
  mirroring `assembleWith`, because the queue is built before any module
  exists. An armed timer keeps the window it was armed with.
- `notes/domain/note_service.dart` — `trashWindow` reader in place of the
  `trashRetention` constant, `notesDueUnder`, and
  `trashedPastRetention` → `trashedPastWindow`.
- `notes/notes_module.dart`, `settings/settings_module.dart`, `app.dart`,
  `main.dart` — the wiring, including reading the theme before `runApp` so a
  cold start does not flash the system theme.

**The screen**
- `settings/presentation/settings_screen.dart`, `settings_cubit.dart`,
  `settings_state.dart`, `widgets/choice_sheet.dart` — **new**, with a cubit
  per `T013`. Closed choice sheets, so there is nothing to validate.
- `notes/presentation/notes_list/widgets/app_drawer.dart` — the Settings tile
  opens it and is no longer disabled.

## Tests

`fvm flutter analyze` clean. `fvm flutter test`: **678 passed, 9 skipped**
(the `test/integration/` cases, which skip themselves without a backend).
`fvm dart format .` applied.

New:
- `test/settings/client_settings_test.dart` — defaults with nothing stored;
  reading writes no row; choosing the value in force writes nothing; each
  setter queues the settings record; the wire round trip; a value arriving
  from another device; an absent field leaving this device's own alone; a
  pre-field snapshot reading as unset; a non-integer refused; signing out
  returning to the defaults; the purge using the window that is set; and the
  count behind the confirmation.
- `test/settings/device_preferences_test.dart` — the default, a remembered
  choice, a watcher seeing a change, the theme surviving
  `clearAccountData()`, the device id still surviving it, and the account's
  own data still going.
- `test/settings/settings_screen_test.dart` — what the tiles show; a longer
  window written without asking; a shorter one asking and naming the count,
  with cancel changing nothing and confirm writing; a shorter window with
  nothing due asking nothing; the cadence; the theme writing no record at
  all; and the drawer tile opening the screen.
- `test/sync/snapshot_queue_test.dart` — the installed cadence is the one a
  record waits out, and a change is read at the next record rather than
  re-arming a running timer.
- `test/app_test.dart` — `MaterialApp.themeMode` follows the device
  preference without a restart.

Changed: `test/support/test_services.dart` now wires the note service to the
settings service the way `NotesModule` does (its `trashWindow` parameter
stays, as an override for purge tests) and gained `dispose()`;
`tearDownHarness` calls it, because under `FakeAsync` an uncancelled drift
stream makes `database.close()` hang. `test/app_test.dart` re-installs its
own cadence after pumping the app, since the app now installs the account's
over whatever the queue was built with.

## Documentation

- `doc/adr/0013-…` — the trash window is a setting; new revision covering
  devices that disagree about it mid-propagation, and why that costs nothing.
- `doc/adr/0016-…` — the interval is a setting, built rather than future; new
  revision on installing the reader and on not re-arming armed timers. The
  retention policy stays deferred.
- `doc/adr/0027-…` §3 — the revisit its own text asked for. *Proceed* still
  holds, but on a new premise: the fields are no longer write-once, and what
  a lost race costs is one re-selection. Keep-both and re-assemble are named
  and rejected.
- `doc/architecture.md` — the settings record's field list, the lazy-write
  rule, why the theme is not there, and the trash-window wording.
- `frontend/doc/architecture.md` — the settings section, the reader on
  `NoteService`, the layer and table listings, and the rule that a device
  preference is not an account setting.
- `doc/security.md` — one sentence: its residual argues the settings payload
  is near-constant-size, and two small integers do not change that.

## Follow-up

- The Trash screen (`F011`) is still the missing surface: the window is now
  changeable, but there is nowhere in the app to see what is in the trash.
- The cadence's wire resolution is whole seconds, which is why `app_test`
  cannot express its millisecond debounce through the setting.
- Unknown payload fields are still not round-tripped (out of scope here);
  a build older than these fields drops them from a record it rewrites.
