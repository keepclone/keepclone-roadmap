# F130 — result

## Commit

```text
feat(settings): keep how this device lays out its list, beside its sort

The core kept this device's note order and nothing else, so the
grid/list choice had no home: the list's toggle forgot it. The layout
arranges the open account's list as the sort does, so it takes the
sort's lifetime and storage, a meta row cleared at sign-out that no
pass carries. A grid/list choice rather than a column count, because
the count is the window's width. The theme stays in the shell: it has
to hold before any account opens and after a sign-out.

Closes F130
```

## Summary

`DeviceSettings` carries `note_layout: NoteLayout { Grid, List }`,
default `Grid`; `Command::SetNoteLayout { layout }` answers `Done`,
stores the layout as JSON in this device's `meta` under `note_layout`.
It is answered beside the reads, off the write half, so it moves no
view and raises no event even when time has moved something. A stored
value that does not parse reads as `Grid`, and a sign-out clears it. The bindings are regenerated; `mobile/lib` is
unchanged, and no shell reads the layout yet (F137).

## Changes

```yaml
core/crates/keepclone-core/src/application/messages.rs:
  NoteLayout, DeviceSettings.note_layout, Command::SetNoteLayout
core/crates/keepclone-core/src/application/settings.rs:
  typed DeviceSettingKey<T> constants for both keys, default, write and
  read; the sort and the layout share one write helper and one
  read-with-fallback helper
core/crates/keepclone-core/src/application.rs:
  re-export; SetNoteLayout answered beside the reads
core/crates/keepclone-core/tests/application_account.rs:
  default and other-device assertions; four new tests
core/crates/keepclone-core/tests/session.rs:
  a layout does not outlive a sign-out
core/bindings/flutter/src/third_party/.../application/messages.rs:
  the NoteLayout stub
core/bindings/flutter/src/frb_generated.rs,
mobile/packages/keepclone_core/lib/src/rust/**: generator output
mobile/test/**: 15 DeviceSettings literals in 11 files gain the layout
core/doc/architecture/application-api.md:
  SetNoteLayout in the vocabulary; the device half and why the theme
  is not in it
```

## Tests

```yaml
cargo fmt --check:                       clean
cargo clippy --all-targets -D warnings:  clean
cargo test:                              960 passed, 0 failed
generate, twice + collision filter:      prints nothing; status unchanged
mobile fvm dart format .:                0 changed on the second pass
mobile fvm flutter analyze:              no issues
mobile fvm flutter test:                 +1123, all passed
keepclone_core package analyze:          no issues
noteLayout in generated Dart:            8
git diff --stat -- mobile/lib:           empty
"column count stay" in application-api:  none
```

Each load-bearing test was seen red under its mutation (40-log.md).

## Documentation

`application-api.md` updated. `mobile/doc/architecture/settings.md`
already says the theme is the shell's, and was left alone; the list's
unpersisted toggle is described where F137 will wire it.

## Follow-up

None beyond F137, which wires the list's toggle to this setting.
