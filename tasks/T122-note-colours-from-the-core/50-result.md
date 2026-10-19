# Result — T122

## Commit

Committed under the lead, on `refactor/T122-note-colours-from-the-core`
in agent2, rebased onto `3a863672`; tip `a7eca633`.

```text
e7260864 refactor(core): work out in the core what a note's colour paints
4979e663 refactor(mobile): paint a note's colour and the theme from the core
45c3eb9b doc(notes): say the core reads a note's colour and holds the theme
a7eca633 test(mobile): hold the core's colours through the bridge to the fixture
```

Each names T122 in its body; there is no `Closes` footer, because the
status is the lead's to set.

## Summary

How a note's colour is painted moved from the Android shell into the
core, together with the fixed theme colours the rules are measured
against. The core reads the stored text once per card and per note.
It hands a shell `Option<NoteColour>`:

- `None` is Default.
- `Swatch { index, light, dark }` is one of Keep's eleven, matched in
  any case.
- `Shade { light, dark }` is any other `#RRGGBB`.
- `Unreadable` is any other text.

Each painted case carries a `Fill { surface, control }` per
brightness, as `0xRRGGBB`. `theme()` answers both schemes (46
Material 3 roles each, the amber values written out) and the palette.
The Flutter shell builds its two `ThemeData` from `theme()` once,
before `runApp`. It picks a fill for the brightness it draws in and
parses no hex. The stored colour stays an optional string, verbatim,
with no check at a write.

Where to look first:
- `core/crates/keepclone-core/src/colour.rs` holds the rules and their
  tests.
- `messages.rs` holds the new types.
- `mobile/lib/app_theme.dart` and `mobile/lib/notes/colour/` are the
  shell side.

**One visible difference, by the lead's decision B.** The flat fills
are identical, but round-control rims are one level off at their
anti-aliased edges. The core hands the control fill rounded to 8 bits;
Flutter used to get an unrounded double. Every flat fill, every note
surface and every theme role is byte-identical. Only the anti-aliased
rim pixels of round controls move, by one level of 255. The frames
are below, for the maintainer at the accept.

## Acceptance Criteria

| Criterion | Evidence | What it showed |
|---|---|---|
| The palette, the readable-shade rule, the control step and the fixed theme colours live in the core; `note_palette.dart` holds no hex parse and no colour rule, and `app_theme.dart` no seed | `colour.rs` holds `PALETTE`, `LIGHT`, `DARK`, `CONTROL_STEP`, `DARK_START` and the search. `grep -rnE "alphaBlend\|HSLColor\|computeLuminance\|fromSeed\|toUpperCase\|int\.parse\|RegExp\|Colors\.amber" mobile/lib` | No match at the tip. At `3fc379f0` the same patterns match 9 lines of `note_palette.dart` and 3 of `app_theme.dart`, plus the `toUpperCase` compares in `selection.dart` and the sheet |
| The core's API states what a shell is handed for a note's colour and guarantees it: a fill to paint, or none | The `NoteColour` and `Fill` doc comments in `messages.rs`, copied into the generated Dart. `application-api.md`, "What a shell paints for a note's colour". The test `a_card_and_a_note_say_what_the_stored_colour_paints` (`tests/application.rs`) | A session answers a card and a note with `Swatch { index: 2 }` for `#fff8b8`, `Shade` for `#0000FF`, `Unreadable` for `red`, and `None` for no colour, the note's equal to the card's. The doc states the ink guarantee and its one edge: the rounded control over an imported colour can be 4.48:1 |
| The swatch contrast test runs in Rust under `cargo test`, every swatch at 4.5:1 against the ink in both brightnesses; the readable shade is tested there too | 13 tests in `colour.rs`. `the_core_paints_what_the_shell_painted_for_every_colour_in_the_vectors` holds both fills of 1023 colours equal to `vectors/note_colours.json`, written from the base Dart rule before any edit | All pass in `cargo test`. The vector test can fail: it compares against values Dart computed, not the core. While porting, the imported-control claim failed on the rounded value at 4.48:1, so it now claims the unrounded control, as the Dart test did |
| Android paints every swatch, an imported hex and an unreadable value as it did before this task, shown on a device | Under the lead's override of V13, frames from a throwaway widget test over the real screens, before at `3fc379f0` and after at `a7eca633`, with the "after" fills taken from a real session's card answers. In `artifacts-a7eca633/`, with `frames-compare.txt` | 10 of 24 pairs are byte-identical: both lists (eleven swatches, Default, `#0000FF`, `#FFFF00`, unreadable), the editor on the unreadable note, the sheet over Default, and the start screen stopped and slow. 14 differ only on round-control rims, 26 to 502 pixels a frame, each by one level, by decision B. The device step has not been run, because the emulator is held (see Follow-up) |
| P001 says the theming rules and values are the core's and the theming tooling the shell's; ADR-0033 says where the reader lives | Draft edits in `45c3eb9b` (see Documentation) | `cairn adr check`: no findings |

## Changes

```yaml
core:
  src/colour.rs:         new. The palette (name, light, dark), the two
                         fixed schemes with the reasons for the ground
                         and the hairlines, the readable search, the
                         control step, theme(), note_colour(), and their
                         tests
  src/application/messages.rs: NoteColour, Fill, ThemeColours, Swatch,
                         SchemeColours; Card.colour and Note.colour are
                         Option<NoteColour>
  src/application.rs:    re-exports the five
  src/application/cards.rs, editor.rs: read the stored text through
                         note_colour
  src/lib.rs:            mod colour; pub use colour::{note_colour, theme}
  vectors/note_colours.json: new (V12)
  fixtures/theme.json:   new (V11); a test holds theme() equal to it
  tests/application*.rs: colour asserts moved to NoteColour; the
                         64-byte and kept-verbatim tests read the stored
                         text through a second device over the same file
  bindings/flutter/src/api.rs: theme()
  bindings/flutter/src/third_party/.../messages.rs: the NoteColour stub
  bindings/flutter/src/frb_generated.rs: regenerated
mobile:
  packages/keepclone_core/lib/src/rust/**: regenerated
  lib/core/core_bindings.dart: theme() on the seam
  lib/main.dart:         reads theme() in the .wait before runApp,
                         beside F157's mover; KeepcloneApp takes light
                         and dark
  lib/app_theme.dart:    the two ThemeData from SchemeColours, role for
                         role, with no seed, and NotePaletteTheme
  lib/notes/colour/note_palette.dart: paintOf (pick a brightness),
                         colourOf, NotePaletteTheme; no rule
  lib/notes/colour/note_colour_sheet.dart: the palette from the theme;
                         takes NoteColour?; ticks per V7
  lib/notes/list/selection.dart: sharedColourOf over NoteColour (V7)
  lib/notes/list/widgets/note_card.dart, editor/note_editor_screen.dart,
  editor/open_note_editor.dart: paint from NoteColour
  test/support/theme_fixture.dart: new. Decodes the fixture, builds the
                         themes, decodes a NoteColour for golden_path
  test/support/core_harness.dart: draws under the app's light theme
  test/app_theme_test.dart, test/notes/colour/note_palette_test.dart: new
  test/notes/colour/note_palette_contrast_test.dart: removed; its claims
                         are in colour.rs
  test/**:               colour fixtures moved to NoteColour, as listed in
                         the plan's Analysis
  tool/measure/core_version_test.dart: theme() through the real library
                         equals the fixture, role by role and swatch by
                         swatch (rolesOf, describedPalette in
                         theme_fixture.dart), so a failure names what
                         differs
  lib/auth/connect_screen.dart, lib/sync/widgets/sync_status_action.dart:
                         comments no longer say the scheme is seeded
  doc/slices/colour/meta.yml: edge to core; app/meta.yml: edge to colour
```

## Tests

At the tip, or at a tree equal to it in every file the check reads:

```yaml
cd core && cargo fmt --check:                       clean
cd core && cargo clippy --all-targets -- -D warnings: clean
cd core && cargo test --no-fail-fast:               2208 passed, 0 failed,
                                                    64 ignored, 121 suites
cd core && cargo clippy --target wasm32-unknown-unknown -p keepclone-wasm
  -- -D warnings:                                   clean
cd core && wasm-pack build bindings/wasm --release --target web: built
generator, run twice; md5 of the 9 generated files
  before and after the second run:                  identical (0 lines)
collision line ('randomly pick one' | perl):        prints nothing
cd core && cargo build -p keepclone-flutter:        built
cd mobile/packages/keepclone_core && fvm flutter test:    25 passed
  ... fvm flutter analyze:                          no issues
  ... fvm dart format .:                            0 changed
cd mobile && fvm dart format .:                     0 changed
cd mobile && fvm flutter analyze:                   no issues
cd mobile && fvm flutter test:                      2470 passed
cd mobile && fvm flutter test tool/measure/core_version_test.dart: 2 passed
cd mobile && fvm flutter test tool/measure/start_over_test.dart:   1 passed
cd core && cargo ndk -t arm64-v8a -t x86_64 -o ../mobile/android/app/src/main/jniLibs
  build --release -p keepclone-flutter:             built
cd mobile && fvm flutter build apk --debug:         built app-debug.apk
cairn arch check:                                   no findings
cairn adr check:                                    no findings
```

The plan names no live suite, so none was run. `core_bridge_test.dart`
needs a backend and was not run either.

Once, logged and not committed: the core's values were taken from
`AppTheme.light` and `.dark` at `3fc379f0`, role for role.
`test/app_theme_test.dart` holds the built schemes equal to the
fixture on all 46 roles. `background` and `onBackground` fall back to
`surface` and `onSurface`, which equal the base values. Only
`surfaceVariant` differs (V4); nothing reads it.

### Frames

All of them are in `<store>/tasks/T122-note-colours-from-the-core/artifacts-a7eca633/`:
- `before/` and `after/`, 24 PNGs each.
- `frames-compare.txt`: per pair, identical, or the count and the step
  of the differing pixels.
- `editor-fog-dark-compare.png` and `sheet-fog-dark-compare.png`: the
  differing pixels, drawn in red.
- `T122-frames_test.dart.txt`: the throwaway test.
- `T122-core-answers.json`: the session answers the "after" side read.

The state of the frames: flat fills identical, round-control rims one
level off at anti-aliased edges, by design B.

### Device step for the next device batch (not run: the emulator is held)

1. Install `app-debug.apk` built from the tip; the `cargo ndk` row runs
   first.
2. Open a note with each of the eleven swatches and with Default, and
   open the colour sheet over it, in light and in dark.
3. Write an imported `#0000FF` and an unreadable value (for example
   `red`) through a throwaway writer, such as a colour step in the
   second-device example. No shell path writes either. Open both in
   light and in dark.
4. Compare with the host frames. Expect the same fills, and the sheet
   ticking the swatch, Default, or nothing for the imported and
   unreadable notes (V7).

## Documentation

The records were drafted in this task, target only, for the
maintainer at the accept:

- **P001 r3** (`doc/principles/P001-one-core-and-a-shell-per-platform.md`):
  - The core's list gains the theme's colours and the rules over them.
  - The shell's word "theming" becomes the theme's tooling and the
    platform's inputs to it, and spacing and type are named.
  - `revised: 2026-10-19`, with a dated entry citing RFC025 e.
- **ADR-0033** (`doc/adr/0033-note-colour-is-a-hex-rendered-per-brightness.md`):
  - The r3 and r9 evidence paths and the table's path now point to
    `colour.rs`. The prose names the core's tests in place of the Dart
    test.
  - `binds:` gains `core/crates/keepclone-core/src/colour.rs`.
  - A new section, "The core reads it, and a shell paints what it is
    handed", explains why the alternative of a parsed value at the
    data boundary stays rejected.
  - `revised: 2026-10-19`, with a dated entry that names the rim change.
  - No preference claim (r4, r6, r7, r10) changed.
- **ADR-0038** is not edited (V15). Its "platform glue … the theme" is
  read as the theme's tooling and its mode, which stay the shell's.
  That is the lead's reading, named here for the maintainer.

Docs updated:
- Core: `core/doc/architecture/application-api.md` (the pure calls; the
  card's colour row; a new section on what a shell paints),
  `core/doc/architecture/bindings.md` (`theme()` beside the pure calls,
  F099, the `powf` caution), `core/doc/slices/application/application.md`.
- Shell: `mobile/CLAUDE.md` Theming (V14), `mobile/doc/architecture.md`,
  and in `mobile/doc/architecture/`: `settings.md` (the trap now binds
  `colour.rs`), `editor.md`, `notes-list.md`, `pictures.md`, `auth.md`
  (the `tertiary` is a fixed core value, not seeded).
- Slices, under `mobile/doc/slices/`: `app/app.md`, `colour/colour.md`,
  `core/core.md`, and the colour edges' reasons in `list/meta.yml` and
  `editor/meta.yml`.
- `doc/toolbox.md`: the vector and theme files, and what
  `core_version_test.dart` asks.

Read and left alone: `doc/architecture/records.md` (each device still
renders its brightness from the one stored value) and
`core/doc/architecture/document.md` (the stored colour is unchanged).

## Follow-up

- **Device step:** run it in the next device batch, as listed under
  Tests.
- **4.5:1 on the rounded control:** filed by the lead apart (see
  Noticed).

## Noticed

- **The rounded control can miss 4.5:1.** Over an imported colour, the
  8-bit control the screen paints reads under 4.5:1 against the ink
  for 88 of 1012 imported colours in light and 13 in dark (lowest
  4.482:1 and 4.488:1). The rule's unrounded control clears it, and
  this was so before the task. The lead filed it apart.
- **Ligature nit:** Dart's `toUpperCase` is full Unicode and the core's
  swatch match is ASCII only. A text such as `#ﬀf475` (a ligature)
  could match Sand before and is unreadable now. No writer emits it.

## Steps the lead's brief took over

- The lead sets the status and runs `roady task review`; this task ran
  no status command.
- I committed in the worked repository, with permission. I committed
  nothing in the store.
- The device frames were replaced by host frames from a throwaway
  widget test (the lead's V13 override).
- The rounding was settled by the lead's decision B.
