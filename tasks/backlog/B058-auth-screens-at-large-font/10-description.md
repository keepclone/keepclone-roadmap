# Fit the kit, rename and join screens at the largest font in landscape

# Abstract

At font scale 2.0 in landscape the recovery kit dialog overflows by
372 px and hides the kit, the rename dialog overflows by 78 px with the
keyboard up, and the join form's labels are cut off.

# Context

A person with the system font at its largest turns the phone sideways:

```yaml
Account -> Recovery kit:
  the dialog overflows by 372 px; the kit text - the one thing the
  dialog is for - is off screen and cannot be scrolled to
Devices -> rename, keyboard up:
  the dialog overflows by 78 px
connect screen, join form:
  the field labels truncate - "Recovery code or passphra…"
where: mobile/lib/auth/recovery_kit_dialog.dart,
       mobile/lib/auth/devices_screen.dart (the rename dialog),
       mobile/lib/auth/connect_screen.dart
```

Each should scroll, and every word of the kit should be reachable.

# Goal

Every auth screen and dialog is usable at font scale 2.0, in both
orientations, with the keyboard up.

# Acceptance Criteria

- The kit dialog's content scrolls, and the kit text is reachable at
  2.0 landscape.
- The rename dialog does not overflow with the keyboard up.
- The join form's labels are read whole (wrapped, or moved where they
  fit).
- A widget test per screen at `textScaler: TextScaler.linear(2.0)` on a
  landscape phone size, asserting no overflow.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F111`'s `50-result.md`, by-hand check 8 (Galaxy S23, Android 16)
