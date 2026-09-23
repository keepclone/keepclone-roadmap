# F121 — result

## Commit

```text
feat(settings): give the phone its settings, a dark theme and a kit row

mobile/ had no settings screen: the drawer's tile said "not built", the
app painted light whatever the phone said, and a person who dismissed
the one-shot kit offer had only the account screen to find it again.

The screen offers the old client's three rows under Keep's headers.
The trash window and the snapshot cadence are the core's: every window
is asked about through TrashDueUnder before it is written, and an
OutOfRange refusal is said with its bounds. The theme mode is the one
preference the shell keeps, in the keystore under a name the core never
names, so a sign-out keeps it; it is read before runApp so the first
frame is already in it, and held above the phase route. The dark ground
is the amber seed's own, with a hairline round an uncoloured note in
dark only. The kit row has no dismissal: it goes when the core says
saved.

Closes F121
```

## Summary

- A new `settings` slice (`mobile/lib/settings/`) reaching only `core`:
  the screen, the choice sheet, and the theme mode (store + notifier).
- The app root reads the mode before `runApp` (1 s timeout, system on
  any failure), holds it above `PhaseRoute`, and paints
  `AppTheme.light` / `AppTheme.dark` from it.
- The kit is minted and shown through one `auth` path,
  `show_recovery_kit.dart`, used by the account screen and — as a
  callback handed in by the composition root — by settings' row.
- The list gains the Settings tile and `onSettings` (paused like
  `onAccount`), and an uncoloured card gains a dark-only hairline.

Where to look: `settings_screen.dart` `_writeTrashWindow` (no Dart
comparison), `theme_mode_store.dart` (the name, the fallback),
`main.dart` (the read before `runApp`, the notifier above the route).

## Changes

```yaml
lib:
  main.dart:                     the read before runApp; KeepcloneApp
                                 holds ThemeChoice and paints themeMode;
                                 PhaseRoute pushes settings and hands it
                                 the kit path
  app_theme.dart:                light and dark from the amber seed;
                                 darkGround, darkHairline
  settings/settings_screen.dart: kit row, Display options, Notes
  settings/theme_mode_store.dart: shell.theme_mode over ShellSecureStore
  settings/theme_choice.dart:    the ValueNotifier and its one write
  settings/widgets/choice_sheet.dart: the bottom sheet for all three rows
  auth/show_recovery_kit.dart:   mint, say a refusal, show the dialog
  auth/account_screen.dart:      its kit row calls that path
  notes/list/widgets/notes_drawer.dart: Settings tile, onSettings
  notes/list/notes_list_screen.dart:    onSettings, under pausedDuring
  notes/list/widgets/note_card.dart:    the dark-only hairline
test:
  theme_mode_test.dart:          tests 1-3 over one fake keystore
  settings/theme_mode_store_test.dart: test 4, the 1 s default, write/read,
                                 a refused write
  settings/settings_screen_test.dart:  tests 5-7, a failed read, a
                                 refused theme write, no dismissal
  notes/list/note_card_hairline_test.dart: the hairline in dark only
  notes/list/notes_drawer_test.dart: the screen tiles, Settings among
                                 them, from Notes, Archive and a label
  phase_route_test.dart, auth/no_secret_is_rendered_test.dart,
  notes/list/{notes_drawer,notes_list_screen,notes_list_selection}_test:
                                 construction sites; the no-secret walk
                                 pages back from the real settings screen
docs:
  doc/architecture/settings.md:  new; four traps
  doc/architecture.md, doc/architecture/{auth,notes-list}.md,
  doc/slices/{README.md,app/*,auth/auth.md,list/list.md,settings/*},
  CLAUDE.md (Theming)
```

## Tests

```yaml
fvm dart format .:                               0 changed
fvm dart format --output=none --set-exit-if-changed .: exit 0
fvm flutter analyze:                             No issues found
fvm flutter test:                                +998, all passed (baseline +964)
cairn arch check | grep mobile/:                 nothing (10 unused, as main)
grep _NotBuiltYet by Settings:                   0
grep -rln flutter_secure_storage mobile/lib:     secure_store_adapter.dart only
grep -rn shell.theme_mode mobile/lib | wc -l:    1
```

Tests 1-7 were each seen red under the plan's mutation, and so were
the five the review added: the dark-only hairline, a refused theme
write, the kit row having no dismissal, the Settings tile from every
drawer context, and the 1 s default timeout. `40-log.md` names each
change and its failure.

**Open — the phone check, by hand on an Android phone (the lead's):**

1. Dark chosen, phone light, app killed, cold start: the first Flutter
   frame (probe, then list) is dark; a dialog and a sheet are dark.
2. Sign out: the connect screen is dark. System: follows the phone.
3. Kit unsaved: the row is first on Settings; save it; it is gone.

## Documentation

- New `mobile/doc/architecture/settings.md`: the menus against the
  core's bounds, the trash window's ask (trap), the mode's name (trap),
  the read before `runApp` and the launch window (trap), the dark theme
  and the hairline (trap), the kit row.
- Index, slice pages and `mobile/CLAUDE.md` Theming made true;
  `notes-list.md`'s drawer slots and `auth.md`'s kit path follow.
- Left alone: `offer_recovery_kit.dart`'s doc comment (it names F121's
  row as a different affordance, which holds).

## Follow-up

- #8: the Android launch window follows the phone's mode, so a dark
  choice on a light phone shows a light window before a dark first
  frame. Closing it means setting the night mode natively
  (API 31+ `setApplicationNightMode`), in `android/`.
