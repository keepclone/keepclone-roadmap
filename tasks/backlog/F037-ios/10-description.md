# Bring the Flutter shell to iOS

# Abstract

The shell F100 builds for Android, on iOS for the first time: the core
as an `.xcframework`, the keychain behind the secure-storage port, the
foreground-sync limits iOS sets.

# Context

Unit 12 of F100's map, moved here when F100 was split on 2026-09-20 so
that F100 closes on Android. ADR-0038 makes Flutter the shell for both
phones and iOS a target for the first time. `prototype.md` named it once
as a nice-to-have; there is no `ios/` directory in any tree.

**The constraint is a machine.** An iOS build needs macOS and Xcode, the
development machine is Linux, and the maintainer has a hosted builder's
free tier and no Mac yet. Until that changes this task cannot be
executed, only prepared.

What the work is, once it can start: the core's Flutter binding built
for the iOS targets and packed as an `.xcframework`; the keychain
through the `SecureStore` port (F103); the same foreground-sync limits
ADR-0021 describes for Android, read against what iOS allows a
backgrounded app; the phone's TLS route (U007's decision) confirmed on
iOS; the golden path on an iOS simulator. The shell's Dart is F100's and
should carry over unchanged — where it does not is a finding.

APNs belongs to live delivery (F034) and is not this task's.

## Open questions

- Whether a hosted macOS builder is enough to develop on, or only to
  build on: U007 records whether its free tier compiles the crate.
- The App Store's expectations of an open-source, self-hosted client,
  and whether distribution is the store, TestFlight or neither at first.
- Background fetch, and the share sheet as a way into a note.
- Whether the editor's input layer (U009) behaves the same under the
  iOS keyboard, or needs its own pass on a device.

# Goal

The app built from `mobile/` runs on iOS over the same core, with the
keychain holding what the Android keystore holds, and passes the golden
path on a simulator.

# Acceptance Criteria

- The core builds for the iOS targets from a pinned toolchain with a row
  in `doc/toolbox.md`, and the app links it as an `.xcframework`.
- The golden path passes on an iOS simulator against a backend of this
  branch, checked twice over as on Android.
- The keychain fills `SecureStore`; signing out leaves nothing a later
  launch could unlock.
- What iOS does to a backgrounded sync is written into ADR-0021's page
  or a revision of it.
- How the app is distributed is settled and written down.

# Evidence

- ADR-0038 (the phones); ADR-0021; ADR-0010
- F100's description, the map; U007's result
- `doc/design-notes/2026-09-20-shell-over-the-core-the-cut-and-the-order.md`
- `prototype.md:52`
