# Move the sort and layout saves to the settings, and test the sort's refusal

# Abstract

The calls that save the list's sort order and layout sit with the sync
commands, though they write this device's settings; they landed there by
accident. Separately, the sentence the list says when saving a sort
order is refused has no test, while the layout's has one.

# Context

```yaml
mobile/lib/core/core_sync.dart:138-161:
  five settings commands sit at the end of the CoreSync extension:
  settings (the read), setSnapshotCadenceSeconds, markRecoveryKitSaved,
  setNoteSort and setNoteLayout. None is sync: they read and write
  Settings, the account's half and this device's. The file's own header
  names the pass, the schedule, the status and what is not moving
no settings extension exists:
  lib/core/ has CoreAccount, CoreViews, CoreNotes, CoreEditor and
  CoreSync; the move needs a home made for it
the callers, each using only settings commands from core_sync.dart:
  lib/notes/list/notes_list_screen.dart   settings, setNoteSort,
                                          setNoteLayout
  lib/settings/settings_screen.dart       settings,
                                          setSnapshotCadenceSeconds
  lib/auth/account_screen.dart            settings
  lib/auth/offer_recovery_kit.dart        settings
  lib/auth/recovery_kit_dialog.dart       markRecoveryKitSaved
test gap:
  notes_list_screen.dart's _chooseSort says "The sort could not be
  changed. Try again." on a refusal; no test reaches that branch. The
  layout's sentence is pinned in notes_list_screen_test.dart (F137)
```

Decided: all five settings commands move into one new extension,
`CoreSettings`, in `mobile/lib/core/core_settings.dart`; `CoreSync`
keeps only sync. Moving the two writes alone would leave the settings
read and the other two writes with sync, which is the same misplacement.

Nothing on screen changes, so there is no Keep behaviour to match.

# Goal

The settings commands sit in an extension of their own, apart from sync,
and the sort's refusal sentence is pinned.

# Acceptance Criteria

- `settings`, `setSnapshotCadenceSeconds`, `markRecoveryKitSaved`,
  `setNoteSort` and `setNoteLayout` are members of `CoreSettings` in
  `mobile/lib/core/core_settings.dart`, and no longer of `CoreSync`.
  Each sends the command it sent before, and each caller changes its
  imports only.
- A list-screen test pins what a refused sort does: the list says the
  sentence, and the sort in force and the open view stay as they were.
- The two pages that list the core seam's files name the new one.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean,
  and `cairn arch check` passes.

# Evidence

- `F137`'s preparation findings (the lead's note of 2026-09-23)
- `mobile/lib/core/core_sync.dart:138-161`, read at 0166a47b
- `mobile/lib/notes/list/notes_list_screen.dart:676-688` (`_chooseSort`)
