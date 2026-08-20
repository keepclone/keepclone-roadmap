# Plan

## Analysis

### What the list does today

`NotesListCubit` holds all three view controls in `NotesListState` and
nothing else ever sees them:

```text
notes_list_cubit.dart:36-38   the seeded defaults: manual,
                              manual.naturalDirection, 2 columns
notes_list_cubit.dart:57-68   _subscribeToNotes(), called from the
                              constructor and from every change
notes_list_cubit.dart:203-206 setColumnCount -- emits, nothing else
notes_list_cubit.dart:215-219 setSortOrder -- emits and re-subscribes
```

Order and direction are **query** state: a drift stream carries its own
`ORDER BY`, so changing either re-subscribes rather than reversing a list in
memory (`frontend/doc/architecture/notes-list.md`). The column count is not
— it is an argument to the layout (`ADR-0031`) and only has to be emitted.

The two call sites are in `notes_list_screen.dart:371-382`: the column
toggle in the search-bar pill, and the sort sheet's result.

### Where a device preference lives

`settings/data/device_preferences.dart` reads and writes `key_value` rows
for the theme and the trash banner. Two shapes there are the ones this task
follows:

- **an unrecognised stored value degrades**: `_themeModeOf` falls back to
  `ThemeMode.system` rather than throwing, because a row written by a build
  that offered a mode this one does not must still produce a usable screen
- **whether a key survives signing out is a claim, made once**, in
  `core/database/key_value_table.dart`: `deviceScopedKeys` is what
  `AppDatabase.clearAccountData` keeps, and `trashBannerDismissedKey` is
  the precedent for a key that is deliberately *not* in it

### The slice boundary, and why the shape changes

`cairn arch check` reports no findings today, and it is the notes slice's
one `approved_exceptions` entry that keeps it that way:
`trash_cubit.dart` importing `settings/data/device_preferences.dart`. The
notes list would be a second such import. `frontend/doc/slices/README.md`
§"The two exceptions" says the list only shrinks, and names the repair:
publish a device-preference read that does not mark the settings record
dirty. So the port is built here and the exception goes.

Two of the three crossings this creates are already declared: the notes
slice may reach `settings/domain/**`, and the settings slice may reach
`notes/domain/**` (its screen already counts notes through `NoteService`).
The third is the composition root, which declares
`settings/data/device_preferences.dart` for the pre-frame theme read and
now needs `settings/domain/**` beside it — the root wires layers, which is
the same reason it already reaches `auth/data/` and `sync/data/`.

### Where the values are resolved

`ClientSettings.fromSnapshot` is the shape to copy: nullable storage in,
values-with-defaults out, resolved once so no caller decides what an absent
value means. Its mirror for the list is a value in `notes/domain/`, because
the invariants are the note domain's: manual is not reversible, and the
column count is one of the two the pill offers.

## Implementation Strategy

Three moves, in this order.

**1. Split `DevicePreferences` into rows and meaning.** The data class
becomes rows-only — `value(key)`, `valuesOf(keys)`, `watchValue(key)`,
`setValue(key, value)` — and the typed vocabulary moves up into a new
`DevicePreferencesService` in `settings/domain/`: `themeMode`,
`watchThemeMode`, `setThemeMode`, `watchTrashBannerDismissed`,
`dismissTrashBanner`, and the notes list's three. Every consumer moves to
the service in the same pass; nothing outside the settings slice imports
the data class afterwards.

**2. Give the notes list its preferences as one value.**
`NotesListPreferences` in `notes/domain/` carries `sortOrder`,
`sortDirection` and `columnCount`, with `fromStored(order:, direction:,
columnCount:)` resolving three nullable strings against the defaults. One
value read in one go rather than three accessors, because the direction
invariant needs the order beside it: a direction stored against an order
that is not `reversible` resolves to that order's `naturalDirection`.

The stored form is the Dart `name` of each enum and the column count as a
decimal string, which is what the theme already does (`mode.name`). It is
the right trade *here and only here*: nothing on the wire reads these rows,
so a renamed identifier costs one preference falling back to its default
rather than a record nobody can decode — which is exactly why
`RecordKind.wireName` is spelled out and this is not.

**3. Restore before the first query, persist on every change.** The cubit
takes the service, and its constructor starts an async restore instead of
subscribing:

```text
constructor      -> unawaited(_restoreView()); subscribe to labels
_restoreView()   -> read the value, guard isClosed, emit it,
                    mark restored, _subscribeToNotes()
_subscribeToNotes() -> returns early until restored, so the first
                    notes query is the one that already carries the
                    user's order
setSortOrder     -> Future<void>: emit, re-subscribe, write
setColumnCount   -> Future<void>: emit, write
```

The notes stream's own first emission is already asynchronous, so this adds
a key-value read to a path that was never synchronous — no new class of
flash, and the gate removes the one this would otherwise introduce.

**Read once, not watched.** The theme is watched because another screen
writes it while the app runs; these three are written only by the cubit
that reads them. A stream would be a second source of truth for the list's
own state, racing the emits it already makes.

### Shapes rejected

- **A field on the settings record.** What the task was created as, and
  reversed on 2026-08-20: it would put a view control on the wire and mark
  the account's record dirty for a choice about one screen.
- **A second `approved_exceptions` entry** for `notes_list_cubit.dart`.
  Cheapest diff, and it turns a recorded wart into a pattern. The registry
  is a number that only shrinks.
- **`NotesViewPreferences` inside `notes/data/`**, reading `key_value`
  itself. No exception needed and no port to build — but two classes would
  then write the same table, and "what this installation prefers" would
  stop being one thing.
- **Three typed accessors** on the service instead of one value. The
  manual-plus-direction invariant would have to be applied by the cubit,
  which is where it would later be applied differently.

## Files to Modify

| File | Why it changes |
|---|---|
| `frontend/lib/core/database/key_value_table.dart` | three new keys, each saying why it is *not* in `deviceScopedKeys` |
| `frontend/lib/settings/data/device_preferences.dart` | rows only: get, watch, set and a multi-key read; the `ThemeMode` mapping leaves |
| `frontend/lib/settings/domain/device_preferences_service.dart` | new: the slice's published door to every device preference |
| `frontend/lib/notes/domain/notes_list_preferences.dart` | new: the three view controls as one value, with the defaults and the direction invariant |
| `frontend/lib/notes/presentation/notes_list/notes_list_cubit.dart` | takes the service; restores before the first query; persists both changes |
| `frontend/lib/notes/presentation/notes_list/notes_list_screen.dart` | the two call sites await the now-`Future` setters |
| `frontend/lib/notes/presentation/trash/trash_cubit.dart`, `trash_screen.dart` | through the service — the import that closes the exception |
| `frontend/lib/settings/presentation/settings_cubit.dart`, `settings_screen.dart` | through the service |
| `frontend/lib/settings/settings_module.dart` | holds and provides the service |
| `frontend/lib/main.dart` | builds the repository and the service; the pre-frame theme read goes through the service |
| `frontend/lib/app.dart` | the field's type, and `_SignedInApp` hands the service to the cubit |
| `frontend/doc/slices/notes/meta.yml` | `approved_exceptions: []` |
| `frontend/doc/slices/app/meta.yml` | the settings port gains `settings/domain/**` |
| `frontend/doc/slices/settings/meta.yml` | the notes port's `why` gains the list's view controls |
| `frontend/doc/slices/README.md` | "The two exceptions" becomes one, and the repair it named is done |
| `frontend/doc/slices/settings/settings.md` | the two stores are still apart, but the door is now a service |
| `frontend/doc/architecture/settings-and-bootstrap.md` | what is a device preference, what clears on sign-out, and the port |
| `frontend/doc/architecture/notes-list.md` | §"The order the list runs in, and which way": the paragraph saying neither is written anywhere |
| `frontend/doc/architecture/trash.md` | the banner is dismissed through the service |
| `frontend/test/settings/device_preferences_test.dart` | retargeted at the service; the three new controls added |
| `frontend/test/notes/notes_list_preferences_test.dart` | new: defaults, degrading, the direction invariant |
| `frontend/test/notes/notes_list_screen_test.dart` | new group: the list opens in what it was left in |
| `frontend/test/support/test_harness.dart`, `frontend/test/app_test.dart`, `frontend/test/settings/settings_screen_test.dart` | wiring |

## Task Checklist

1. Add `notesSortOrderKey`, `notesSortDirectionKey` and
   `notesColumnCountKey` to `key_value_table.dart`, each with the reason it
   stays out of `deviceScopedKeys`.
2. Reduce `DevicePreferences` to rows: `value`, `valuesOf`, `watchValue`,
   `setValue`. Nothing typed stays behind.
3. Write `DevicePreferencesService` over it, carrying the theme mapping and
   the banner unchanged in behaviour.
4. Write `NotesListPreferences` in `notes/domain/`: fields, defaults,
   `columnCountChoices`, `fromStored`, and the direction invariant.
5. Add `notesListPreferences()`, `setNotesListOrder(order, direction)` and
   `setNotesListColumnCount(count)` to the service.
6. Rewire `main.dart`, `app.dart`, `settings_module.dart`,
   `settings_cubit.dart`/`settings_screen.dart`, `trash_cubit.dart`/
   `trash_screen.dart` and the harness onto the service.
7. Restore and persist in `NotesListCubit`; make both setters
   `Future<void>` and await them at their call sites.
8. Delete the notes slice's `approved_exceptions` entry; update the three
   slice manifests, `slices/README.md` and `settings/settings.md`.
9. Update `settings-and-bootstrap.md`, `notes-list.md` and `trash.md`.
10. Tests: the preference value, the service, sign-out, and the screen
    opening in what it was left in.
11. Run the done gate.

## Boundaries

- **The settings record is not touched.** No field on `SettingsSnapshot`,
  no column on `settings_table.dart`, no change to `SettingsService`,
  `SettingsRepository`, `SettingsRecordHandler.payloadFields` or the
  payload generation. `DevicePreferencesService` never takes a
  `RecordGateway` and never marks anything dirty — that separation is why
  these preferences are not in `SettingsService` at all
  (`frontend/doc/slices/settings/settings.md`).
- **Do not add the three keys to `deviceScopedKeys`.** Decided
  2026-08-20: they clear with the account, like the trash banner. Adding
  one there is a claim it describes the installation.
- **Do not rename `DevicePreferences` or move its file.** The app slice's
  `may_depend_on` and three documentation pages name that path; the class
  becomes rows-only and keeps its name.
- **Do not touch `watchNotes`, `_termsFor` or `NoteRepository`.** `F059`
  settled which ordering term a direction reaches and which four it must
  not. This task chooses the order; it never applies one.
- **Do not add fields to `NotesListState`.** All three are already on it,
  so nothing regenerates: no `build_runner` run belongs in this task.
- **Do not make the preferences a watched stream** in the cubit, and do
  not persist from the screen. One reader, one writer, one place.
- **Leave the archive and the trash alone.** They share the list's state
  as they do today, and the trash still has no order control.
- **No new dependency**, and no new table: `key_value` already exists and
  `schemaVersion` stays 1.

## Definition of done

```sh
cd frontend && fvm dart format .
cd frontend && fvm flutter analyze     # no issues
cd frontend && fvm flutter test        # all green
cairn arch check                       # no findings

# the exception is gone, not merely unused
grep -rn "settings/data/device_preferences" frontend/lib/notes/   # nothing
grep -n "approved_exceptions" -A 1 frontend/doc/slices/notes/meta.yml
# -> approved_exceptions: []

# the record really was left alone
git diff --stat main -- frontend/lib/settings/data/settings_table.dart \
  frontend/lib/settings/domain/settings_snapshot.dart \
  frontend/lib/settings/domain/settings_service.dart   # no output
```

## Risks

| What could go wrong | What would show it |
|---|---|
| `emit` after `close()` when the restore lands on a disposed cubit — a widget test that pumps and pops inside one frame | "Cannot emit new states after calling close"; the guard is `isClosed` after the await |
| The first notes query runs before the restore, and the list flashes the default order | The screen test that stores `title` and asserts the titles without an intervening settle; the `_restored` gate is what fixes it |
| `unawaited_futures` is on, so the two setters becoming `Future<void>` breaks `flutter analyze` at their call sites | `analyze` reports it; both sites await |
| The pre-frame theme read is dropped while moving `main.dart` onto the service, and the app flashes the system theme | `app_test.dart`'s stored-theme test |
| A key added to `deviceScopedKeys` by reflex, so a preference outlives the account that set it | The sign-out test asserting the three are gone and the theme is not |
| The service grows a `SettingsService` dependency for convenience, and a column toggle starts pushing a record | `client_settings_test.dart`'s "reading a setting writes no settings row" still passes; a new test asserts the queue is empty after toggling |
