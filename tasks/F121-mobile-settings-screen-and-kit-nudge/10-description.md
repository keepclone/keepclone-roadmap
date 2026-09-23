# Give mobile/ the settings screen, and a standing nudge to save the recovery kit

# Abstract

Mobile/ has no settings screen, no dark theme and no way to choose one, and nothing keeps reminding a person who has not saved the recovery kit.

# Context

Split from `F112` on 2026-09-21. Settings are typed all the way down in the core (`application-api.md`), in an account half and a device half: the trash window with `TrashDueUnder`'s warning, the snapshot cadence, `OutOfRange`. `F111` left the standing nudge for whoever draws the open phase: a row off `settings.account.recoveryKitSaved`, beside the one-shot offer `F112` makes once per process.
`F112`'s plan (D4) placed it: a row on the settings screen, not a
dialog, and a different affordance from the one-shot offer.

## What the old screen had, and who answers it now

The old client's settings screen (`F025`,
`frontend/lib/settings/presentation/settings_screen.dart`) had three
rows, and every one is still answered:

```yaml
Theme:             system / light / dark   -> the shell (decided below)
Trash window:      7, 14 or 30 days        -> Settings.account.trashWindowDays,
                                              SetTrashWindowDays, TrashDueUnder
Version snapshots: 2, 5, 10 or 30 seconds  -> Settings.account
                                              .snapshotCadenceSeconds,
                                              SetSnapshotCadenceSeconds
```

The menus are the shell's; the bounds are the core's (`OutOfRange`,
`application-api.md`, "A value is bounded, not drawn from a closed
set"). The old client decided in Dart whether a new window was shorter
before asking for the count; the core's `TrashDueUnder` already counts
nothing for a window at least as long, so the shell asks every time and
decides nothing. Nothing the old screen offered is left without an
answer, so no core task comes out of it. The old client's other device
preferences are elsewhere: the sort is the core's (`F109`), the column
count is `F137`'s, and the trash banner's dismissal is gone by design
(`mobile/lib/notes/list/trash_screen.dart`: Keep's is permanent).

## The theme mode joins this task (2026-09-22)

`F111`'s device check 8 found the shell has no dark theme: dark and
light screenshots are pixel-identical on a Galaxy S23. The old client
had one, and a Theme row on its settings screen choosing system, light
or dark for this installation (`frontend/lib/app.dart`,
`frontend/lib/settings/presentation/settings_screen.dart`). It was a
per-device preference on the settings screen, so the picker belongs
here, and the dark palette with it — the row is meaningless without
something to switch to. `mobile/lib/notes/list/theme/note_palette.dart`
already carries each note colour's dark value; what is missing is the
app's own dark `ThemeData` and the picker. The mode does not belong in
the core: it answers `Settings` only while the account is open, a
sign-out drops every one of its tables, and Keep keeps the theme across
a sign-out and paints it on the sign-in screen (`F130`'s preparation,
which left the theme out of `DeviceSettings` for that reason). The
shell keeps it, as decided below.

The same device checks found that BACK dismisses the kit dialog right
after an account is created, leaving the kit "Not saved yet" with the
account screen as the only way back to it. The standing kit row below
is that way back; nothing more is added for it.

A shell unit: Dart only, in `mobile/`, against `F110`'s fakes, with no
rule state in Dart (`F100`, "Leading a set of these tasks").

## Decided with the maintainer (2026-09-23)

- **A shell may keep persistent state that is bound to no account and
  reveals nothing about the person's data.** The theme mode is such
  state. Account-bound state, and anything that reveals user data,
  stays in the core.
- **The theme mode lives in `flutter_secure_storage`, under a key of
  its own.** The app already depends on it for the core's `SecureStore`
  port (`mobile/lib/core/secure_store_adapter.dart`), so the choice
  costs no second library; a plain file and `shared_preferences` were
  the alternatives, and a second library buys nothing here. The key is
  never one the core names, so a sign-out's removals leave it: the mode
  is device-bound, account-independent and survives a sign-out.
- **It is read once, before `runApp`.** The keystore read is
  asynchronous, so the app root awaits it and the first frame, the
  welcome and sign-in screens included, paints the chosen mode rather
  than flashing the system one. A read that fails or finds nothing
  answers system.
- **The app root learns of a change from the settings screen's own
  write**, not from a core event: the core never holds the mode, so it
  has nothing to announce.
- **The web shell answers the same way with its own storage**: the
  theme is the shell's there too, not the core's.
- `F130` no longer carries the theme, and this task no longer needs it:
  the settings screen does not draw the notes list's layout, which is
  the list's (`F137`). If `F130` lands first, its new `DeviceSettings`
  field reaches the `DeviceSettings` literals in this task's tests.

# Goal

A person can change what the account and this device let them change, and is reminded to save the recovery kit until they have.

# Acceptance Criteria

- The settings screen is widget-tested over `FakeCoreClient`; `OutOfRange` and the trash-window warning are the core's verdicts, drawn and not re-decided.
- The screen offers the old screen's three rows, under section headers,
  as Keep lays its settings out. A new trash window is written only
  after `TrashDueUnder` has answered for it: a count above zero asks
  first, zero writes at once, and no Dart code compares two windows.
- The standing kit row shows while `recoveryKitSaved` is false and opens `F111`'s dialog; it needs no `notes -> auth` edge that the registry does not already allow.
  It has no dismissal of its own: it goes when the core answers
  `recoveryKitSaved` true, which the dialog's own save records.
- No account-bound state and nothing revealing user data lives outside
  the core; the theme mode is the one device preference the shell keeps.
- A Theme row chooses system, light or dark for this device, stored by
  the shell in `flutter_secure_storage` under its own key. The app
  follows it at once, from the screen's own write; after a restart the
  first frame paints it, because the app root awaits the read before
  `runApp`; a sign-out keeps it and the sign-in screen paints it; system
  follows the phone's own mode. Widget-tested over a fake of that store.
- The app has a dark theme: the screens, the dialogs and the note
  colours' dark values, shown to the maintainer rendered. The ground it
  is painted on is the one chosen from the rendering under the plan's
  "Open to veto"; the note colours' dark values are
  `note_palette.dart`'s and do not change.
- The drawer's settings tile is filled. No new message crosses the
  bridge.
- `cd mobile && fvm flutter analyze` is clean and `cd mobile && fvm flutter test`
  is green with no core library present; `cairn arch check` names nothing
  under `mobile/`.

# Evidence

- `F112`'s `30-plan.md`, the split and the seams it leaves
- `frontend/lib`, the presentation being ported, read-only
- `core/doc/architecture/application-api.md`
- `F111`'s `50-result.md`, by-hand check 8 — no dark theme
- `frontend/lib/app.dart`, `frontend/lib/core/theme/app_theme.dart` —
  the old client's `ThemeMode` and its dark `ThemeData`
- `F130`'s `10-description.md` and `30-plan.md`, "Open to veto" #1 —
  why the theme is not the core's
- `mobile/pubspec.yaml`, `mobile/lib/core/secure_store_adapter.dart` —
  the keystore the app already carries
