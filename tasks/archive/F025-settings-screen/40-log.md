# Execution log — F025 Settings screen

## 2026-08-13 — agent — execution started

Read `00-meta.yml`, `10-description.md`, `20-prompt.md`, `30-plan.md`,
`schema.yml`, `instructions.md`, and the code the plan names: the settings
feature end to end, `snapshot_queue.dart`, `note_service.dart`, `app.dart`,
`main.dart`, `app_database.dart`, `key_value_table.dart`, `app_drawer.dart`,
ADR-0013 / ADR-0016 / ADR-0027, and both architecture docs.

`depends_on` is empty and the plan's premises hold, so nothing blocks
execution. Status moved `ready → in-progress`.

Two decisions taken before writing code, both inside what the plan already
settled:

- **`SettingsService` keeps its cache through its own drift subscription**
  and gains a `dispose()`, which `SettingsModule` calls — matching how
  `NotesModule` disposes `NoteService`. The alternative (refresh the cache
  on every write that goes through this service) would go stale after
  `clearAccountData()`, which wipes the row without passing through the
  service.
- **`trashedPastRetention()` is renamed to `trashedPastWindow()`.** The
  prompt asks for one name across layers and "retention" was the old name
  for the thing that is now the trash window.

Next: the columns, the repository, the snapshot and the wire fields, with
the round trip and the absent-field rule tested first.

## 2026-08-13 — agent — the account's two settings

Columns, repository, snapshot and wire fields first, with the round trip and
the absent-field rule tested before anything rode on them
(`test/settings/client_settings_test.dart`).

`ClientSettings` holds the defaults and the closed sets of choices, so that
"what a setting may be" lives with the setting rather than with the screen.
`SettingsService` publishes it twice: `watch()` for a screen, and a cached
`current` for the two callers that need a `Duration` synchronously.

`_change()` carries the pointers across explicitly and leaves the other
settings alone, which is the repository's absent-means-unchanged rule. A
setter whose value is already in force returns before writing anything — that
is what keeps an account that opened this screen and chose what it already
had without a settings record.

## 2026-08-13 — agent — the three consumers

`SnapshotQueue.debounceWith` mirrors `assembleWith`, `NoteService` takes a
`Duration Function()`, and `DevicePreferences` wraps `key_value` for the
theme. `clearAccountData` now keeps a *set* of device-scoped keys rather than
the device id alone.

Two things the suite taught, both recorded because the next person will hit
them:

**The app's cadence defeats a test's constructor debounce.** `app_test`
passes `SnapshotQueue(debounce: 20ms)`, and `App.initState` now installs the
account's cadence over it — so a note stayed dirty past the debounce and the
editor's close-flush raced `_AppState.dispose()`, which unbinds the note
handler. The test re-installs its own cadence after pumping the app, and says
why. The setting's resolution is seconds, so it cannot express what these
tests need.

**A widget test's `TestHarness` must be built in the test body, not in
`setUp`.** `setUp` runs outside the fake-async zone, so the database and its
streams belong to the real zone; the teardown then awaits work the fake clock
never drives and hangs. Every existing widget test already builds it in the
body — now there is a reason on the record. The first draft of
`settings_screen_test.dart` used `setUp` and hung for exactly this.

## 2026-08-13 — agent — screen, docs, and the ADR revisit

`SettingsScreen` + `SettingsCubit` + `SettingsState` (`T013`), three tiles
over one `showChoiceSheet`. The shorten-window confirmation lives in the
screen and the count comes from `NoteService.notesDueUnder`, so the cubit
does not reach a repository and the dialog is not in the cubit.

Docs in one pass: ADR-0013 (the window is a setting; devices disagreeing
mid-propagation), ADR-0016 (built, not future; the reader is installed, and
an armed timer keeps its window), ADR-0027 §3 (the revisit its own text asked
for — *proceed* still holds, on a new premise), `doc/architecture.md`,
`frontend/doc/architecture.md` (including the device-preference rule) and one
sentence in `doc/security.md`, whose residual makes a claim about the
payload's size.

`fvm flutter analyze` clean, `fvm flutter test` 678 passed / 9 skipped (the
integration tests, which need a backend), `fvm dart format .` applied.

Status moved `in-progress → review`.
