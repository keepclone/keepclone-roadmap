# Log — B084

Branch `fix/B084-picker-search-ignores-accents`, cut from main at
44dc3fab (F144's `SyncNow` already in the generated halves).

## Baseline (P0, 44dc3fab)

```yaml
cargo test --no-fail-fast:   1445 passed, 0 failed, 53 ignored
fvm flutter test:            1666 passed
fvm flutter analyze:         clean (the only issue seen was the first
                             edit's own undefined Command.labelsMatching)
grep toLowerCase lib/notes:  4 hits (label_sheet.dart 68/71,
                             inline_label_picker.dart 69/72)
grep trashed picker:         1 hit (line 71)
grep fn name_contains:       nothing
```

## What the plan did not say

- **The sheet's close re-ask needed the body's focus.** The screen used
  to read every label regardless of focus, so the rows were there when
  the body took the focus back. Asking per token uses `_hashtag`, which
  is null while the sheet holds the focus, so the re-ask after the
  sheet closed asked nothing and the picker kept stale rows (the
  existing test "a label made in the sheet is offered by the # picker
  at once" went red). Fix inside the plan's files: `_bodyFocus` now
  calls `_bodyChanged` (redraw plus ask) instead of `_redraw`, so the
  body taking the focus back is a token change; `_reaskForTheToken`
  forgets the last token so that ask happens. Documented in editor.md's
  picker yaml.
- **The merged/purged core test lives in `tests/application.rs`**, not
  `application_account.rs`: the `a_merged_label` and `purged` fixtures
  are there.
- **No test depends on random ids for its verdict.** The merged test
  reads the survivor and alias back from the fixture, whichever id won;
  so the 20-run rule did not apply, and no filtered cargo run (not a
  toolbox row) was made.
- **Test fakes standing in for the core's fold**: the editor and list
  fakes answer `LabelsMatching` for unaccented names by lower-cased
  containment (the list's also reads ß as ss), and the tests that are
  about accents script the answer per query. `fake_core_client.dart`
  unchanged.

## Mutations (P4), each seen red, then reverted

```yaml
core:
  to_lowercase().contains in name_contains:  3 red (accents, ß, trash)
  drop the active filter:                    2 red (trash, empty query)
  return self.labels() on an empty query:    1 red (empty query)
  LabelsMatching routed as a device command: 2 red (session routing)
mobile set A (one run):
  filter again in Dart + trashed check:  "asked ... drawn as given",
                                         "whatever it carries", and the
                                         stale test (Zürich dropped)
  swallow Object in labelsMatching:      open_note_editor lock test
  draw answer labels in the sheet:       sheet "rows the core matched"
  clear the rows on a failed match:      sheet "match that fails"
mobile set B (one run):
  draw every answer on arrival:          stale-answer test
  re-ask with the create's token:        create re-ask test
  ask for "" on an empty field:          sheet "emptied field"
mobile C:
  ask on every body change:              "nothing is asked until a #"
                                         (and 58 other screen tests)
sheet close re-ask: seen red naturally (above)
```

## Done gate (70f34118)

```yaml
cargo fmt --check:                       clean
cargo clippy --all-targets -D warnings:  clean
cargo test --no-fail-fast:               1451 passed, 0 failed, 53 ignored
cargo build -p keepclone-flutter:        ok
regeneration, second run:                0 lines moved
collision check:                         prints nothing (4 known
                                         one-item names reported)
fvm dart format .:                       0 changed
fvm flutter analyze:                     no issues
fvm flutter test:                        1679 passed
grep toLowerCase lib/notes:              nothing
grep trashed picker:                     nothing
grep fn name_contains:                   one line (43)
```

## Emulator walk

Debug APK of 70f34118 for x86_64 (cargo ndk -t x86_64, then
`flutter build apk --debug --target-platform android-x64`), installed
with `install -r` over the golden-path account on emulator-5554
against the machine-wide stack, as the lead directed (not the plan's
release APK on a stack of its own). `adb shell input text` refuses
non-ASCII; ü, Ü and ß were typed through Gboard's long-press popup
(`input motionevent DOWN`, then MOVE/UP onto the accent). `#` needs
`KEYCODE_POUND` (the device shell reads it as a comment). Frames under
`screenshots/B084-70f34118/`. Restored afterwards: test note deleted
forever, the four labels trashed and deleted forever, the dcb097b APK
reinstalled with `install -r`, `reverse tcp:8080` in place, the list
shows the golden-path account synced.

Tip: 70f34118.
