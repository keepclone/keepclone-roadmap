# Keep the passphrase and devices screens' buttons clear of the navigation bar

# Abstract

The passphrase screen's `Set passphrase` button sits half under the
navigation bar in portrait and cannot be scrolled clear, and in
landscape the Devices screen's bottom button runs under the bar on the
right.

# Context

```yaml
Account -> Passphrase, portrait:
  "Set passphrase" is half under the navigation bar; the page does
  not scroll it clear, and only its top strip takes a tap
Account -> Devices, landscape:
  the bottom button runs under the navigation bar on the right edge
where: mobile/lib/auth/passphrase_screen.dart (the SingleChildScrollView),
       mobile/lib/auth/devices_screen.dart (the ListView)
```

Both look like the same thing: the scrolling body is not padded by the
system's view padding, so its last child can end under the bar.
Edge-to-edge is the default on Android 15+, which is why it shows here.

# Goal

Every button on the auth screens can be scrolled clear of the system
bars and tapped whole, in both orientations.

# Acceptance Criteria

- The passphrase screen's action is fully above the navigation bar in
  portrait, or scrolls there.
- The Devices screen's bottom button clears the bar in landscape.
- The other auth screens are checked for the same and fixed with it.
- A widget test with a bottom and a side `viewPadding` asserts the
  buttons are hit-testable whole.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F111`'s device checks on the Galaxy S23 (Android 16)
