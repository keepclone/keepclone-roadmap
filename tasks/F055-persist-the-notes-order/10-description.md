# Remember the notes list's view controls on this device

# Abstract

The list forgets its order, its direction and its column count every launch

# Context

`NotesListCubit` seeds `sortOrder: manual`, `sortDirection:
manual.naturalDirection` and `columnCount: 2` in its constructor, and
`setSortOrder` and `setColumnCount` only emit
(`notes_list_cubit.dart:36-38,203-219`). Nothing writes any of the three
anywhere, so every launch starts over: a user who arranged their notes by
hand (`F026`), turned the title order around (`F059`) or went to a single
column finds all three back at what this build ships.

**All three are view controls on this device, and none of them tells the
account anything** — decided with the user on 2026-08-20, which reverses
the answer of 2026-08-15 this task was created under. The order was to
have ridden the account's settings record; it does not. It joins the theme
and the trash banner in the `key_value` rows behind `DevicePreferences`,
where a preference that describes the screen in front of you already lives
(`frontend/doc/architecture/settings-and-bootstrap.md`). The settings
record gains no field, and no payload format decision arises
(`doc/adr/0026-payload-format-versioning.md` is not in play).

That reversal is also what brings the column count in. It was excluded on
2026-08-15 for being "a view control on this device, not an account
setting", which is now the description of all three.

## The door the notes list has to come through

`DevicePreferences` sits in `settings/data/`, and the notes slice may not
import another slice's `data/`. `trash_cubit.dart` already holds the one
`approved_exceptions` entry the notes slice has, and
`frontend/doc/slices/README.md` names what would end it: publishing a
device-preference read that does not mark the settings record dirty. The
list would be the second such import, so this task publishes that door
instead — a `DevicePreferencesService` in `settings/domain/` that both
cubits go through — and closes the exception rather than widening it.

The invariant that put these preferences outside `SettingsService` in the
first place is the one the new service has to keep: **every write through
`SettingsService` marks the settings record dirty, and a device preference
must not.** It is a second service over the key-value rows, never a method
on that one, and it never holds a `RecordGateway`.

# Goal

The order, the direction it runs in and the column count are the ones the
user last chose, launch after launch, on this device — and none of it
reaches the account.

# Acceptance Criteria

- The chosen `NoteSortOrder`, its `NoteSortDirection` and the column count
  are written to device-local storage as they change, and the list opens
  in them.
- With nothing stored the list opens on manual, its natural direction and
  two columns — resolved on read, as it does today.
- A stored value this build does not recognise — an order a later release
  added, a direction, a column count nothing offers — reads as the default
  rather than throwing, the way an unrecognised theme reads as "follow the
  system" (`device_preferences.dart`).
- A direction stored against an order that is not reversible resolves to
  that order's `naturalDirection`: manual has one direction and the sheet
  offers no other (`note_sort_order.dart`).
- The list reads the preferences before its first notes query, so no frame
  shows notes in an order nobody chose.
- Nothing about the settings record changes: no payload field, no format
  generation bump, and choosing an order or a column count leaves the
  settings record clean.
- Signing out clears all three and the next account on this device opens
  on the defaults; the theme and the device id still survive it
  (`deviceScopedKeys`).
- `notes/presentation/trash/trash_cubit.dart` no longer imports
  `settings/data/`, `frontend/doc/slices/notes/meta.yml` carries no
  `approved_exceptions`, and `cairn arch check` reports no findings.
- Covered by tests: the defaults over an empty store, a round trip for
  each of the three, an unrecognised value degrading, sign-out clearing
  them while the theme stays, and the real screen opening in the order it
  was left in.

# Evidence

- User instruction, 2026-08-15: persist the ordering, and make the manual
  order the default when nothing is set
- User instruction, 2026-08-20: keep the order **and the direction** on
  the device rather than in the settings record, in local storage that
  does not go on the wire; and the column count with them
- `frontend/lib/notes/presentation/notes_list/notes_list_cubit.dart:36-38`
  — the three seeded defaults; `:203-219` — `setColumnCount` and
  `setSortOrder`, which only emit
- `frontend/lib/settings/data/device_preferences.dart` — where a device
  preference lives, and how an unrecognised stored value degrades
- `frontend/lib/core/database/key_value_table.dart` — the keys, each
  saying whether it survives signing out, and `deviceScopedKeys`
- `frontend/doc/slices/notes/meta.yml`, `frontend/doc/slices/README.md` —
  the exception this closes, and the repair those name
- `F026` — the manual order and its default; `F059` — the direction, left
  explicitly for this task to remember
