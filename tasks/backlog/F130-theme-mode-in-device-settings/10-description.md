# Keep this device's theme mode among its settings

# Abstract

`DeviceSettings` carries the note sort and nothing else, so the theme
mode the old client let a person choose per device has nowhere in the
core to live, and `F121` may keep no preference in a Dart-side store.

# Context

```yaml
core/crates/keepclone-core/src/application/messages.rs
  pub struct DeviceSettings { pub note_sort: ViewSort }
frontend/lib/settings/domain/device_preferences_service.dart
  themeMode(): system, light or dark, per installation
frontend/lib/settings/presentation/settings_screen.dart
  the "Theme" row that picks it
```

On the old client a person opened Settings, tapped Theme and chose
system, light or dark, for this device only. Keep offers the same three
under Settings → Theme. The new shell has no dark theme at all (`F111`'s
device check 8), and `F121` is where the picker and the palette land —
but `F121` reads every per-device preference from the core and
forbids a Dart-side store, and the core has no field for this one.

A new field on a message regenerates the bindings, so this runs alone,
in the slot `F125` and `F128` also take, and before `F121`.

# Goal

The core holds this device's theme mode, and a shell reads and writes
it like the note sort.

# Acceptance Criteria

- `DeviceSettings` carries a theme mode — system, light or dark — that
  defaults to system and is never synced to the account.
- A command sets it, and the settings read answers it, as the note sort
  already is.
- The bindings and `FakeCoreClient`'s fixture are regenerated in the
  same change.
- `cd core && cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings` and `cargo test` are clean; `cd mobile && fvm flutter
  analyze` and `fvm flutter test` are clean.

# Evidence

- `F111`'s `50-result.md`, by-hand check 8 — dark and light identical
- `frontend/lib/settings/domain/device_preferences_service.dart`
- `core/crates/keepclone-core/src/application/messages.rs` —
  `DeviceSettings`
- `F121` — "Per-device preferences that the core holds are read from
  it; none is kept in a Dart-side store"
