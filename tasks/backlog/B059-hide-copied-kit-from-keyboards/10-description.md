# Hide the copied recovery kit from keyboards and clipboard history

# Abstract

Copying the recovery kit puts it on the clipboard as ordinary text, so
afterwards SwiftKey offers the whole kit, API key and recovery code, as
a paste suggestion in any app, and Samsung's clipboard history keeps it.
Android 13 and later can hide clipboard content marked as sensitive, but
Flutter's clipboard cannot mark it, so the fix needs a small Android
call or a plugin.

# Context

A person opens Account → Recovery kit and taps `Copy and close`. From
then on, typing in any app, SwiftKey shows the kit — API key and
recovery code — as a suggested paste, and the Samsung clipboard panel
keeps it in its history.

```yaml
mobile/lib/auth/recovery_kit_dialog.dart:127
  await Clipboard.setData(ClipboardData(text: kit));
```

Android 13+ reads `ClipDescription.EXTRA_IS_SENSITIVE` on the clip:
keyboards and the system preview then hide it, and clipboard histories
are expected to skip it. Flutter's `Clipboard` cannot set that extra,
so the fix is a small platform call (a method channel in the shell's
Android code) or a plugin that exposes it. The old client copied it
plainly too; `F111`'s D2-B chose a copy button knowing the clipboard
cost, and this narrows that cost rather than reopening it.

# Goal

A copied kit is not offered back by the keyboard or kept by the
clipboard history on Android 13 and later.

# Acceptance Criteria

- On Android 13+ the kit is copied with `EXTRA_IS_SENSITIVE` set; below
  13 the copy is unchanged.
- The page's sentence about what the clipboard costs still reads true.
- The copy path is tested over a fake platform call; a by-hand check on
  a handset with SwiftKey confirms no paste chip.
- A new dependency, if one is used, is named with what it buys.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F111`'s `50-result.md`, by-hand check 4 (Galaxy S23, SwiftKey)
- `mobile/lib/auth/recovery_kit_dialog.dart:127`
- `U013` — the neighbouring question of screenshots
