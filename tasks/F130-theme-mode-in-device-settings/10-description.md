# Keep this device's theme mode among its settings

# Abstract

`DeviceSettings` carries the note sort and nothing else. The old client
also remembered two other choices per device, the theme mode and the
notes list's layout. The theme mode is the shell's (`F121`, decided
with the maintainer on 2026-09-23); the layout is account-bound state
and has no home in the core yet.

# Context

```yaml
core/crates/keepclone-core/src/application/messages.rs
  pub struct DeviceSettings { pub note_sort: ViewSort }
core/crates/keepclone-core/src/application/settings.rs
  note_sort in this device's `meta` rows, under NOTE_SORT_KEY
core/crates/keepclone-core/src/application/session.rs
  Command::Settings runs only while the account is Open
core/crates/keepclone-storage/src/lib.rs  clear_account_data
  a sign-out, or a move to another account, drops every table, meta too
frontend/lib/settings/domain/device_preferences_service.dart
  themeMode(): system, light or dark; survives a sign-out
  notes list order, direction, column count (1 or 2): do not survive
mobile/lib/notes/list/notes_list_screen.dart:67-69
  _columnCount = 2, "not persisted (F109)"; the toggle forgets it
```

On the old client a person chose Settings → Theme (system, light or
dark) for this device, as Keep offers. The theme is kept across a
sign-out, because which screen a person is looking at does not change
when an account leaves. The list's arrangement (its order and its one
or two columns) is not kept, because it describes that account's notes.
Keep's own grid/list toggle is also remembered per device.

`F109` put the note sort in the core because it feeds a projection. It
left the theme mode and the column count in the shell
(`core/doc/architecture/application-api.md`, "Settings, typed all the
way down"). The maintainer confirmed that split on 2026-09-23: a shell
may keep state bound to the device and revealing no user data, and
account-bound state stays in the core. This task gives the layout its
home there.

## Decided here, pending the maintainer

- **The list layout joins `DeviceSettings`.** Like the note sort, it
  arranges the list for the account that is open and is cleared at
  sign-out, so it can live in the same `meta` rows with the same
  lifetime and be read in the same place.
- **The theme mode does not.** The core answers `Settings` only while
  the account is Open, and a sign-out empties the whole database. A
  theme kept there would be forgotten at every sign-out, would be
  unreadable on the welcome and sign-in screens, and would be unknown
  on a cold start until the account opens. That makes it platform glue,
  in the sense ADR-0038 gives "the theme", and it stays in the shell.
  `F121` keeps it in flutter_secure_storage. The alternatives that were
  weighed are in `30-plan.md`, "Open to veto" #1.

# Goal

The core holds how this device lays out its notes list, beside the
order it draws the list in. A shell reads and writes that layout the
same way it reads and writes the sort.

# Acceptance Criteria

- `DeviceSettings` carries a note layout, grid or list. It defaults to
  grid, a stored value this build cannot read is treated as grid, and
  it is never synced to the account.
- A command sets the layout and the settings read returns it, as with
  the note sort. The layout survives closing and reopening the account,
  and does not reach the account's other device after a pass.
- Setting the layout changes no view and raises no event.
- The bindings are regenerated in the same change. Every Dart
  `DeviceSettings` literal in `mobile/test` carries the layout, and
  nothing in `mobile/lib` changes behaviour.
- `application-api.md` says which per-device preferences the core keeps
  and why the theme is not one of them.
- `cd core && cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings` and `cargo test` are clean. `cd mobile && fvm flutter
  analyze` and `fvm flutter test` are clean.

# Evidence

- `F111`'s `50-result.md`, by-hand check 8: dark and light are identical
- `F055`'s `50-result.md`: the old client remembered the column count
- `F109`'s `10-description.md`, "per-device preferences"
- `frontend/lib/settings/domain/device_preferences_service.dart`
- `core/doc/architecture/account.md`: a sign-out drops every table
- `F121`, "Decided with the maintainer (2026-09-23)": the theme mode
  is the one device preference the shell keeps
