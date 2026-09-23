# Remember the notes list's layout on this device through the core's setting

# Abstract

The list's grid/list toggle lives in a field the screen forgets, so
every launch opens on two columns. Once F130 gives `DeviceSettings` a
`note_layout`, the list reads it on open and writes it on toggle.

# Context

```yaml
mobile/lib/notes/list/notes_list_screen.dart (at e9f2ba1):
  :71-73   _columnCount = 2, "not persisted (F109)" - the stale comment
  :126-137 _start reads settings().device.noteSort; the layout joins
           that same read, so opening costs nothing more
  :464-477 _chooseSort: setNoteSort first, applied only once stored,
           "The sort could not be changed." otherwise - the pattern
  :553-556 onToggleColumns flips _columnCount in setState alone
  :527     the count also reaches the trash, which has no toggle
mobile/lib/core/core_sync.dart:98 setNoteSort -> Command.setNoteSort;
  setNoteLayout goes beside it, an extension method on CoreClient
F130 (30-plan #2, #3): NoteLayout { Grid, List }, default Grid,
  Command::SetNoteLayout { layout } -> Done; its boundaries leave
  "wiring the list's toggle" and any CoreClient method to this task
```

The old client remembered the view controls per device (F055,
`frontend/lib/settings/domain/device_preferences_service.dart`). The
Google Keep app keeps the grid/list choice on the device across
launches, and one choice lays out every view it has: the notes, the
archive, a label and the trash. The theme mode is the shell's;
account-bound state such as the layout is the core's (F121, decided
with the maintainer on 2026-09-23), so the core's setting is the
layout's home.

# Goal

The notes list opens in the layout this device last chose.

# Acceptance Criteria

- `CoreClient.setNoteLayout(NoteLayout)` sends `SetNoteLayout`.
- The list reads `settings().device.noteLayout` in the same read as the
  sort and draws one column for `List`, two for `Grid`, in every
  destination the list shows, the trash included.
- The toggle writes the layout through the core and changes the layout
  once the core has stored it, as the sort does. A refused write
  leaves the layout as it was and says so.
- A layout chosen, then the screen opened again over the same settings,
  opens in that layout.
- The comment at `notes_list_screen.dart:71-72` goes in the same
  change.
- Widget tests against the fakes: a stored `List` opens on one column,
  the toggle sends the command once, a refused write is said and
  changes nothing, and the layout survives a reopen.
- `cd mobile && fvm dart format .`, `fvm flutter analyze` and
  `fvm flutter test` are clean.

# Evidence

- `mobile/lib/notes/list/notes_list_screen.dart:71-73, 553-556`
- F130's `30-plan.md`, rows #2, #3 and "Boundaries"
- F055's `50-result.md`: the old client remembered the column count
