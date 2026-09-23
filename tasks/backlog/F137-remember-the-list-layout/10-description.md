# Remember the notes list's layout on this device through the core's setting

# Abstract

The list's grid/list toggle lives in a field the screen forgets, so
every launch opens on two columns. Once F130 gives `DeviceSettings` a
`note_layout`, the list reads it on open and writes it on toggle.

# Context

```yaml
mobile/lib/notes/list/notes_list_screen.dart:
  :67-69   _columnCount = 2, "not persisted (F109)" - the stale comment
  :122-134 _start reads settings().device.noteSort; the layout joins it
  :397-409 _chooseSort -> core.setNoteSort; the pattern to follow
  :480-483 onToggleColumns flips _columnCount in setState alone
  :454, :522 the count also reaches the trash screen
mobile/lib/core/core_sync.dart:98 setNoteSort -> Command.setNoteSort;
  setNoteLayout goes beside it, which puts it on CoreClient
F130 (30-plan #2, #3): NoteLayout { Grid, List }, default Grid,
  Command::SetNoteLayout { layout } -> Done; its boundaries leave
  "wiring the list's toggle" and any CoreClient method to a follow-up
```

The old client remembered the view controls per device (F055,
`frontend/lib/settings/domain/device_preferences_service.dart`). The
Google Keep app also keeps the grid/list choice on the device across
launches. The theme mode is the shell's; account-bound state such as
the layout is the core's (F121, decided with the maintainer on
2026-09-23), so the core's setting is the layout's home.

# Goal

The notes list opens in the layout this device last chose.

# Acceptance Criteria

- `CoreClient.setNoteLayout(NoteLayout)` sends `SetNoteLayout`.
- The list reads `settings().device.noteLayout` in the same read as the
  sort and draws one column for `List`, two for `Grid`.
- The toggle writes the layout through the core. A write that fails
  says so, as the sort does. Whether the toggle waits for the write is
  settled at preparation.
- The comment at `notes_list_screen.dart:67-69` goes in the same change.
- Widget tests against the fakes: a stored `List` opens on one column,
  the toggle sends the command, and a refused write is said.
- `cd mobile && fvm dart format .`, `fvm flutter analyze` and
  `fvm flutter test` are clean.

# Evidence

- `mobile/lib/notes/list/notes_list_screen.dart:67-69, 480-483`
- F130's `30-plan.md`, rows #2, #3 and "Boundaries"
- F055's `50-result.md`: the old client remembered the column count
