# Hide the copied recovery kit from keyboards and clipboard history

# Abstract

Copying the recovery kit puts it on the clipboard as ordinary text, so
afterwards SwiftKey offers the whole kit, API key and recovery code, as
a paste suggestion in any app, and Samsung's clipboard history keeps it.
Android lets an app mark a copy as sensitive, so that keyboards and
clipboard histories that honour the mark hide it; Flutter's clipboard
cannot set the mark, so the app needs a small Android call of its own.

# Context

A person opens Account → Recovery kit and taps `Copy and close`. From
then on, typing in any app, SwiftKey shows the kit — API key and
recovery code — as a suggested paste, and the Samsung clipboard panel
keeps it in its history.

```yaml
mobile/lib/auth/recovery_kit_dialog.dart:132     (3d04d23a)
  await Clipboard.setData(ClipboardData(text: kit));
the same dialog, the kit itself:
  SelectableText - its selection toolbar's Copy, and a keyboard's
  copy shortcut, call Clipboard.setData too
flutter's Clipboard.setData (services/clipboard.dart, the SDK pinned in
  mobile/.fvmrc):  sends only the text; the engine's Android side
  builds ClipData.newPlainText and sets nothing else
```

Android reads a boolean extra on the clip's `ClipDescription`,
`ClipDescription.EXTRA_IS_SENSITIVE` (the key
`android.content.extra.IS_SENSITIVE`). Android 13 and later hide a
marked clip in the system's copy preview; a keyboard or a clipboard
history app is expected to read the same extra and hide or skip the
clip, but whether it does is up to that app. Android's guidance is to
set it on every version, whatever the target API level.

The old client copied the kit plainly too; `F111`'s D2-B chose a copy
button knowing the clipboard cost, and `ADR-0019` accepts that a key
"lands in clipboards". This task narrows that cost; it does not reopen
either.

Decided (defaults under a lead, listed as open to veto in
`30-plan.md`):

- every way the dialog copies the kit is marked: the button, the
  selection toolbar's Copy, a keyboard's copy shortcut;
- the mark is set on every Android version, not only 13 and later;
- no new dependency: a method channel of the app's own, a few lines of
  Kotlin.

# Goal

Every copy of the recovery kit the app makes is marked sensitive, so a
keyboard or clipboard history that honours Android's mark neither
offers it back nor keeps it, and the docs say what still sees it.

# Acceptance Criteria

- `Copy and close`, the selection toolbar's Copy and a keyboard's copy
  shortcut in the kit dialog each put the text on the clipboard with
  the sensitive extra set, on every Android version the app runs on;
  none of them goes through Flutter's `Clipboard.setData`.
- A copy the platform refuses leaves the dialog as it does today, and
  leaves a log line that carries no part of the kit.
- On a handset with SwiftKey (Android 13 or later), after each copy
  path: the paste suggestion, the keyboard's clipboard history and the
  system preview are recorded, and pasting by hand still pastes the
  kit.
- `mobile/doc/architecture/auth.md` says what marks the copy, what the
  mark does and does not stop, and what the handset showed.
- No new dependency.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean,
  and the APK builds.

# Evidence

- `F111`'s `50-result.md`, by-hand check 4 (Galaxy S23, SwiftKey)
- `mobile/lib/auth/recovery_kit_dialog.dart:132`, `:209`
- Android: developer.android.com, "Copy and paste" (the sensitive
  content flag) and "Secure clipboard handling"
- `U013` — the neighbouring question of screenshots
