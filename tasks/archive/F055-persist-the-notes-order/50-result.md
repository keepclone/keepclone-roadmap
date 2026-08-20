# Result

## Commit

```
feat(notes): let the list open in the order it was left in

The order, the direction it runs in and the column count were seeded in
the cubit's constructor and written nowhere, so every launch went back to
manual, two columns and whatever the build shipped. All three are choices
about the screen in front of the user rather than about the account, so
they join the theme and the trash banner in the key_value rows and appear
in no payload.

Reaching those rows from the notes slice was the one approved exception
in the client's slice registry: a device preference deliberately had no
service over it, because every write through SettingsService marks the
account's settings record dirty. Rather than let the list be the second
such import, DevicePreferencesService now publishes every device
preference from settings/domain/ and holds no RecordGateway, so the
invariant is structural instead of remembered. DevicePreferences drops to
rows -- get, watch, set, and a multi-key read -- and nothing outside the
settings slice reaches it. The exception is gone rather than widened.

The list reads its three before it subscribes, because a drift stream
carries its own ORDER BY and correcting afterwards would show a frame of
an order nobody chose.

Closes F055
```

## Summary

Three view controls on the notes list — the sort order, its direction and
the column count — are now remembered per device and restored before the
first notes query. Getting there meant publishing the port the slice
registry had been asking for, so the notes slice's one `approved_exceptions`
entry is closed rather than joined by a second.

Where to look, in the order the change happens:

```yaml
what may be stored:  notes/domain/notes_list_preferences.dart
where it is stored:  core/database/key_value_table.dart  (three keys)
who stores it:       settings/domain/device_preferences_service.dart
                     over settings/data/device_preferences.dart (rows only)
who reads it:        notes/presentation/notes_list/notes_list_cubit.dart
```

Nothing about the settings record moved: no payload field, no format
generation, no column, and no change to `SettingsService`. A test asserts
the queue is still empty and the settings snapshot still null after choosing
an order, a column count and a theme.

## Changes

| File | What it now does |
|---|---|
| `frontend/lib/core/database/key_value_table.dart` | three keys — order, direction, column count — each saying why it stays out of `deviceScopedKeys` |
| `frontend/lib/settings/data/device_preferences.dart` | rows only: `value`, `valuesOf`, `watchValue`, `setValue`. The `ThemeMode` vocabulary left |
| `frontend/lib/settings/domain/device_preferences_service.dart` | new. The slice's published door to every device preference; holds no `RecordGateway` |
| `frontend/lib/notes/domain/notes_list_preferences.dart` | new. The three as one value, with the defaults, the closed column-count set and the direction invariant |
| `frontend/lib/notes/presentation/notes_list/notes_list_cubit.dart` | restores before its first query behind a `_restored` gate; both setters are `Future<void>` and persist |
| `frontend/lib/notes/presentation/notes_list/notes_list_screen.dart` | the sort sheet's result is awaited; the column toggle returns its future |
| `frontend/lib/notes/presentation/notes_list/notes_list_state.dart` | the direction's doc no longer says nothing writes it |
| `frontend/lib/notes/presentation/trash/{trash_cubit,trash_screen}.dart` | through the service — the import that closed the exception |
| `frontend/lib/settings/presentation/{settings_cubit,settings_screen}.dart`, `settings_module.dart` | through the service; the module provides it and provides the row store to nobody |
| `frontend/lib/main.dart`, `frontend/lib/app.dart` | build the store and the service; the pre-frame theme read goes through the service, and `_SignedInApp` hands it to the list |
| `frontend/doc/slices/notes/meta.yml` | `approved_exceptions: []` |
| `frontend/doc/slices/{app,settings}/meta.yml` | the root's settings port gains `settings/domain/**`; the settings slice's notes port says what else it reads there |
| `frontend/doc/slices/README.md` | "The two exceptions" is "The one exception", and how the second went is written down as the shape of the next repair |
| `frontend/doc/slices/settings/settings.md` | the two stores are still apart; the door is a second service, and meaning lives above the rows |
| `frontend/doc/architecture/settings-and-bootstrap.md` | a section of its own: what a device preference is, which keys survive signing out and why, and that an unreadable value degrades |
| `frontend/doc/architecture/notes-list.md` | §"The order the list runs in, and which way": remembered, restored before the query, read once not watched |
| `frontend/doc/architecture/trash.md` | the banner is dismissed through the service |

## Tests

```sh
cd frontend && fvm dart format .        # clean
cd frontend && fvm flutter analyze      # No issues found!
cd frontend && fvm flutter test         # All tests passed! 1345 passing, 11 skipped
cairn arch check                        # no findings
```

The 11 skipped are `test/integration/live_backend_sync_test.dart`, which
skips itself when no backend is reachable — unchanged by this task.

Gate greps:

```text
grep -rn "settings/data/device_preferences" frontend/lib/notes/   -> nothing
grep -n  "approved_exceptions" frontend/doc/slices/notes/meta.yml -> []
git diff --stat main -- settings_table / settings_snapshot /
                        settings_service                          -> no output
```

New coverage:

| Where | What it holds down |
|---|---|
| `test/notes/notes_list_preferences_test.dart` | the defaults over nothing stored; a round trip; an unknown order, direction and column count each degrading; a non-numeric count; the direction invariant on `manual` and its absence on every reversible order |
| `test/settings/device_preferences_test.dart` | retargeted at the service; the three round-tripped; unreadable rows degrading; sign-out taking the three while the theme and the device id stay; and choosing an order leaving the settings record clean and the queue empty |
| `test/notes/notes_list_screen_test.dart` | a new group: the **first frame with a card on it** is already in the stored order (not asserted after a settle, which is the only way a flash could be caught); the stored direction is the one the sheet reports; the stored column count is the one it draws; a fresh device opens on manual and two; and both controls write through to this device |

Checked by hand: none. Nothing here is device-only — `tool/golden_path_check.py`
does not touch the sort sheet or the column pill, and no local schema changed,
so it did not need a pass.

## Documentation

Updated: the three slice manifests, `slices/README.md`, `settings/settings.md`,
`settings-and-bootstrap.md`, `notes-list.md`, `trash.md`, and the doc comments
on the two classes that changed shape.

Deliberately left alone:

- **No ADR.** Nothing was settled with the user during execution that the
  plan had not already settled; the record this touches — `ADR-0018`, which
  scopes the settings record to the account's settings — is the one the
  boundary was already drawn from.
- **No trap block.** Nothing here took real effort to work out that the
  prose on its own page does not carry. The one hazard — a first query on
  the wrong order — is a named gate in the code with a test that fails when
  it is removed, which is not the shape a trap is for.
- **`doc/toolbox.md`** — no command changed.
- **`tool/golden_path_check.py`** — no local schema change and no golden-path
  step touched.

## Follow-up

- **Nothing restores the *view*.** The archive, a label filter and the
  scroll position still start over each launch; `NotesView` is deliberately
  not among the three, since where the user was is not the same claim as how
  they had it arranged. No task exists.
- **The column count is still an input rather than a width-derived value**
  (`notes-list.md` §"What this leaves for later"). Remembering it does not
  change that: a device that stored 2 and is then run on a wide window still
  draws 2.
- **The client's exception list is down to one** — `sync/sync_module.dart`
  reaching `auth/data/session_store.dart`, ended by moving `Session` into
  `auth/domain/`. Still separate work, and still has no task.
