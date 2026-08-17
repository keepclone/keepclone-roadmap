# Plan — F025 Settings screen

## Analysis

**The mechanism exists.** `lib/settings/` already holds a table, repository,
service, snapshot and record handler; the settings record derives its own id
and syncs (ADR-0018). Two new nullable columns and two new payload fields is
the whole account-settings change. The work is mostly delivery: getting a
changed value to the two places that consume it, and one screen.

**Three consumers, three different delivery problems.**

| Setting | Consumer | Problem |
|---|---|---|
| Trash window | `NoteService.trashedPastRetention()` | `final Duration` set at construction; `NotesModule` already holds `SettingsService`, so an injected reader is easy |
| Cadence | `SnapshotQueue.markDirty()` | built in `main.dart` **before** any module, so it cannot take the service |
| Theme | `MaterialApp.themeMode` in `app.dart` | needs to rebuild on change, and is read above the sign-in gate |

**The theme is not an account setting.** Chosen during preparation: it lives
in `KeyValueEntries`, exempted from `clearAccountData()`. That keeps
`SettingsService`'s invariant intact — every write on it marks the settings
record dirty, and a device preference must not.

**Reading must not create the row.** `SettingsSnapshot` is deliberately
absent until something writes it (`doc/security.md`). So the accessors
return defaults over a null snapshot; only the screen's writes call `store`.

**ADR-0027 §3 is the one ADR this genuinely disturbs.** It permits a forked
settings push to "proceed" because the fields are "write-once or monotonic
in practice", and asks to revisit when settings grows fields where they are
not. Two user-editable scalars are exactly that. The conclusion to record:
*proceed still holds* — a lost race on a duration costs the user one
re-selection, not data, and nothing else in the record is derived from
either field. Say that, rather than leaving the ADR's premise false.

## Implementation Strategy

**One cached current value, read synchronously.** `SettingsService` gains a
`ClientSettings` value object (trash window + cadence, defaults baked in), a
`Stream<ClientSettings> watch()` over the drift query, and a synchronous
`ClientSettings get current` kept up to date by the service's own
subscription and seeded with defaults. A timer needs a `Duration` now, not a
`Future<Duration>`, which is what makes the cached value worth having.

Delivery then falls out:

- `SnapshotQueue` gains `debounceWith(Duration Function())`, mirroring the
  existing `assembleWith`. `App.initState` installs
  `() => settingsService.current.snapshotCadence` after building
  `SettingsModule`. An already-armed timer is not re-armed; the next
  `markDirty` picks the new value up.
- `NoteService` takes `Duration Function() trashWindow` in place of
  `Duration trashRetention`, defaulted to `() => const Duration(days: 7)` so
  existing tests keep working. `NotesModule` passes
  `() => settingsService.current.trashWindow`.
- `DevicePreferences` (new, `lib/settings/data/`) wraps `KeyValueEntries`
  for the theme: `Future<ThemeMode> themeMode()`, `Stream<ThemeMode>
  watchThemeMode()`, `Future<void> setThemeMode(ThemeMode)`. Built in
  `main.dart` beside `SnapshotQueue`, its value awaited before `runApp` so a
  cold start never flashes the wrong theme, and the object passed into `App`
  the same way `snapshotQueue` is. `App` wraps `MaterialApp` in a
  `StreamBuilder<ThemeMode>` seeded with that initial value.

**The screen.** `SettingsScreen` + `SettingsCubit` + `SettingsState` under
`lib/settings/presentation/`, per `T013`. Three `ListTile`s opening choice
sheets — no free numeric entry, so there is nothing to validate and no way
to set a harmful value:

- Trash window: 7 days (default), 14, 30.
- Snapshot cadence: 2s, 5s (default), 10s, 30s.
- Theme: System (default), Light, Dark.

**The confirmation.** On picking a shorter window, the cubit asks
`NoteService` how many trashed notes fall before `now - newWindow`
(`NoteRepository.trashedBefore` already answers this) and, if any, the
screen shows a dialog naming the count. Cancel writes nothing. Add a small
`Future<int> notesDueUnder(Duration window)` to `NoteService` rather than
letting the cubit reach a repository.

**Persistence shape.** Both new columns nullable; null means "never set,
use the default". `SettingsRepository.store` gains two `int?` parameters
with absent-means-unchanged semantics, like `recoveryKitSaved` — the two
pointers stay required, because forgetting one there clears the account's.
`applyRemote` treats an absent field as "keep this device's own", matching
the pointer rule.

## Files to Modify

**Settings feature**
- `settings/data/settings_table.dart` — `trashWindowDays`, `snapshotCadenceSeconds`, both `integer().nullable()`
- `settings/data/settings_repository.dart` — the two new store parameters, and read them into the snapshot
- `settings/data/device_preferences.dart` — **new**, the theme over `KeyValueEntries`
- `settings/domain/settings_snapshot.dart` — `trash_window_days`, `snapshot_cadence_seconds` on the wire
- `settings/domain/client_settings.dart` — **new**, the value object with the defaults
- `settings/domain/settings_service.dart` — `current`, `watch()`, `setTrashWindow`, `setSnapshotCadence`, and `applyRemote` carrying absent fields
- `settings/settings_module.dart` — take `DevicePreferences`, provide it and the service, own the subscription, dispose it
- `settings/presentation/settings_screen.dart`, `settings_cubit.dart`, `settings_state.dart` — **new**

**Wiring**
- `main.dart` — build `DevicePreferences`, await the theme, pass both down
- `app.dart` — `initialThemeMode`/`devicePreferences` params, `StreamBuilder` around `MaterialApp`, `snapshotQueue.debounceWith(...)` in `initState`
- `database/app_database.dart` — exempt the theme key from `clearAccountData()`
- `core/database/key_value_table.dart` — `themeModeKey`, documented like `deviceIdKey`

**Consumers**
- `sync/data/snapshot_queue.dart` — `debounceWith`, `_debounce` becomes a function
- `notes/domain/note_service.dart` — `trashWindow` reader, `notesDueUnder`, and the `trashRetention` → `trashWindow` rename
- `notes/notes_module.dart` — pass the reader
- `notes/presentation/notes_list/widgets/app_drawer.dart` — the Settings tile opens the screen

**Tests**
- `test/support/test_services.dart` — `trashRetention` param follows the rename
- `test/settings/` — new tests per the prompt's list
- `test/integration/live_backend_sync_test.dart` — follows the rename

**Docs**
- `doc/adr/0013-…md` — the trash window is a setting now, not a constant
- `doc/adr/0016-…md` — the interval is built, not future
- `doc/adr/0027-…md` §3 — the revisit its own text asks for
- `doc/architecture.md` — the Settings record's field list; the trash-window
  wording at 424-425
- `frontend/doc/architecture.md` — the settings section, and the rule that a
  device preference is not an account setting

## Task Checklist

1. Columns, repository, snapshot, wire fields. Test the round trip and the
   absent-field rule first — they are the contract the rest rides on.
2. `ClientSettings`, `current`, `watch()`, the two setters.
3. `DevicePreferences` + the `clearAccountData` exemption + its test.
4. `SnapshotQueue.debounceWith`, `NoteService.trashWindow`, the rename, and
   the module wiring. Suite green here before any UI.
5. `main.dart` / `app.dart`: initial theme, `StreamBuilder`, cadence hook.
6. Cubit, state, screen, the three choice sheets.
7. `notesDueUnder` and the shorten-window confirmation.
8. Drawer tile.
9. Widget tests: tile opens the screen, a change writes, cancel does not.
10. Docs and the three ADRs, in one pass.
11. `fvm flutter analyze`, `fvm flutter test`, `fvm dart format .`.

## Adjustments during execution

The strategy above held. What it did not name:

- **`trashedPastRetention()` is now `trashedPastWindow()`**, and
  `note_record_handler.dart` follows it. The prompt asked for one name across
  layers, and "retention" was the old name for the window.
- **`test/support/test_services.dart` wires the note service to the settings
  service**, the way `NotesModule` does, with its `trashWindow` parameter
  kept as an override for purge tests. Otherwise no test could reach the
  wiring the app actually uses.
- **`TestServices` gained `dispose()` and `tearDownHarness` calls it.** The
  settings service now follows its own row, and under `FakeAsync` a drift
  query stream that is never cancelled makes `database.close()` hang.
- **`test/app_test.dart` re-installs its own cadence** after pumping the app,
  because the app installs the account's over whatever the queue was built
  with, and the wire's resolution for the setting is seconds where those
  tests need milliseconds.
- **`settings/presentation/widgets/choice_sheet.dart`** is one sheet for all
  three tiles rather than three near-identical ones.
- **`doc/security.md`** gained a sentence: its residual argues the settings
  payload is near-constant-size, which is a claim two new fields touch.

## Risks

- **Wiring the wrong 5s.** `SyncModule.interval` is the sync poll and
  `SnapshotQueue.debounce` is the cadence. ADR-0016 means the second.
- **Creating the settings row by reading it.** Every accessor must tolerate
  a null snapshot and return the default. A regression here is invisible
  locally and shows up as the security residual in `doc/security.md`.
- **Devices disagreeing about the trash window mid-propagation.** A device
  that has not pulled the new window purges on the old one; ADR-0013's
  convergence assumes every device runs the same window against the same
  `trashedAt`. It self-heals on the next pull and the confirmation dialog
  covers the destructive direction, but say so in the ADR-0013 edit rather
  than leaving the next reader to find it.
- **Schema version.** `schemaVersion` is 1 with no migration strategy and a
  comment saying to add a real migration "the moment there is an install
  worth migrating". There is none, so folding the two columns into version 1
  is correct — do not start a migration chain for them.
- **Theme flash on cold start.** Avoided only by awaiting the preference
  before `runApp`. Reading it inside a `StreamBuilder` with no seed puts a
  system-themed frame on screen first.
