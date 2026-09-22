# Give mobile/ the settings screen, and a standing nudge to save the recovery kit

# Abstract

Mobile/ has no settings screen, no dark theme and no way to choose one, and nothing keeps reminding a person who has not saved the recovery kit.

# Context

Split from `F112` on 2026-09-21. Settings are typed all the way down in the core (`application-api.md`), in an account half and a device half: the trash window with `TrashDueUnder`'s warning, the snapshot cadence, `OutOfRange`. `F111` left the standing nudge for whoever draws the open phase: a row off `settings.account.recoveryKitSaved`, beside the one-shot offer `F112` makes once per process.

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
app's own dark `ThemeData` and the picker. The core has nowhere to keep
the mode (`DeviceSettings` holds only the note sort), which is `F130`,
so this depends on it.

The same device checks found that BACK dismisses the kit dialog right
after an account is created, leaving the kit "Not saved yet" with the
account screen as the only way back to it. The standing kit row below
is that way back; nothing more is added for it.

A shell unit: Dart only, in `mobile/`, against `F110`'s fakes, with no
rule state in Dart (`F100`, "Leading a set of these tasks").

# Goal

A person can change what the account and this device let them change, and is reminded to save the recovery kit until they have.

# Acceptance Criteria

- The settings screen is widget-tested over `FakeCoreClient`; `OutOfRange` and the trash-window warning are the core's verdicts, drawn and not re-decided.
- The standing kit row shows while `recoveryKitSaved` is false and opens `F111`'s dialog; it needs no `notes -> auth` edge that the registry does not already allow.
- Per-device preferences that the core holds are read from it; none is kept in a Dart-side store.
- A Theme row chooses system, light or dark for this device, stored
  through `F130`'s setting; the app follows it at once and after a
  restart, and system follows the phone's own mode.
- The app has a dark theme: the screens, the dialogs and the note
  colours' dark values, shown to the maintainer rendered.
- The drawer's settings tile is filled. No new message crosses the
  bridge beyond `F130`'s.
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
