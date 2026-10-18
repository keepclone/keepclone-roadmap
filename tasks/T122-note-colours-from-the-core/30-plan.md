# Plan: T122, a note's colour painted from the core

Prepared 2026-10-19 under the v2.1 lead, against `agent1` at
`4574eefc` (level with `main`). No maintainer in the session: every
open choice is a default below, open to veto. Line numbers are at
`4574eefc`. T122 starts after T112 lands; every assumption that rests
on T112's plan names the line it rests on (Definition of done, "Resting
on T112").

```yaml
what moves:   the eleven swatches with Keep's light and dark values and
              their names; the readable shade of any other #RRGGBB
              (ADR-0033 r4, r9); the control step 0.07; the theme's
              colours, as fixed values copied from what AppTheme gives
              today. All of it to the core, computed there once
what stays:   the stored colour, Option<String>, verbatim (ADR-0033
              r5; T112); SetColour as T112 leaves it; theme tooling
              (ThemeData), the theme mode and which brightness shows;
              spacing and typography (ADR-0031)
what is painted: nothing changes. Every fill, control and theme role
              keeps its value; the frames are a byte-identical
              before/after check
records:      P001 r3 and ADR-0033 (paths, binds, a dated entry),
              drafted by the executor and named in 50-result.md for the
              maintainer at the accept. RFC025 (accepted e) and the
              2026-10-18 split in 10-description.md authorise both
```

## Open to veto

| # | Default taken | Why | The other way |
|---|---|---|---|
| V1 | `Card.colour` and `Note.colour` become `Option<NoteColour>`. `None` is Default. `NoteColour` is `Swatch { index, light, dark }` (its place in the palette), `Shade { light, dark }` (an imported `#RRGGBB`), or `Unreadable` (paints as Default; the note keeps the text). Each `Fill` is `{ surface, control }`, `0xRRGGBB` as `u32`. The raw string leaves the messages | The core does not know the brightness: the theme mode is the shell's device preference and the system's brightness a platform input, so a flip must not wait on a read. The control is what r9 bounds, so it is the core's too. `None` for Default keeps the golden-path fixtures (`"colour": null`) and every `Card(...)` a test builds without a colour. No shell file reads the string once the fill and the swatch travel | One brightness, named by the shell in a command, re-read on every flip; or the step left as a constant the shell applies (a rule in the shell); or the raw string kept beside a new field |
| V2 | The fills travel on every `Card` and `Note` the core answers, computed where it builds them (`cards.rs:42`, `editor.rs:1031`): at a view's open, for each changed note's card, and on every note read. The theme and the palette come from one pure call, `theme()`, read once before `runApp`. Per frame the shell picks a brightness from fields it holds and computes nothing | Measured (scratch probe, release, x86 host): the readable search costs 0.88 µs per imported colour for both brightnesses together; a swatch is a table lookup. A view answer already re-projects only changed notes (`application.rs:419-459`), so a keystroke costs one card and one note. Today the same search runs in Dart on every rebuild of the editor's scaffold (`note_editor_screen.dart:729`, inside a `ListenableBuilder` on the editor) and of each card (`note_card.dart:313`) | A synchronous pure call per build: an FFI call per card per frame, and a browser shell cannot answer it within a frame from the core's worker (`bindings.md:519-571`). A table at start only: it cannot cover an imported hex without the rule in the shell |
| V3 | The fixed set is every colour role that Flutter 3.41's `ColorScheme.fromSeed` sets and is not deprecated (45 per brightness), at the values `AppTheme.light`/`.dark` give at `4574eefc`, the ground and the two hairlines included. Named after the Material 3 roles | `app_theme.dart` keeps no seed (AC 1), so every role needs a source, and the split settled on 2026-10-18 makes theme values the core's. Material Web names its CSS tokens the same (`--md-sys-color-on-surface`), so a browser shell maps them one to one | Only what the core's rules read plus the four named (ground, hairlines, `onSurface`, `onSurfaceVariant`), and the other roles as literals in `app_theme.dart`: a shell then keeps theme values, which the revised P001 would say it does not |
| V4 | The deprecated `background`, `onBackground`, `surfaceVariant` are not carried; `ColorScheme`'s getters fall back to `surface`, `onSurface`, `surface` | The app reads none of them; the framework reads `background` in `snack_bar.dart:652` and `stepper.dart:488` only. Holds only if the parity check shows `background == surface` in both brightnesses (assumption A12); otherwise the executor carries `background` and says so | Carry all three, which needs a `deprecated_member_use` exception in `analysis_options.yaml` or at the call site |
| V5 | The palette's names (Coral … Chalk) travel in the core's palette, as English | They are Keep's own names and the screen reader's label; they are product data, the same on every platform, and the app has no localisation. A shell list of names keyed by index is the two-parallel-lists drift ADR-0033 r3 rejects | The names as shell wording, keyed by the swatch's index |
| V6 | The colour sheet reads the palette through a `ThemeExtension` on each `ThemeData`, carrying that brightness's fills; the list and the editor open the sheet as today | It is Flutter's way to put custom colours in a theme, follows the brightness by itself, and keeps `mobile/CLAUDE.md`'s "take colours from `Theme.of(context)`" | A `Provider` of the palette above `MaterialApp` |
| V7 | The sheet ticks from `NoteColour`: Default for `None`, swatch *i* for `Swatch { index: i }`, nothing for `Shade` and `Unreadable`. The list's shared colour (`selection.dart:123-136`) is the selected cards' `Option<NoteColour>` when all are equal, else `None` (Default ticked, as today) | No case-insensitive compare of hex text is left in a shell. Effect a person could see: a selection mixing two *different* unreadable values, or two hexes that paint exactly alike, ticks nothing where today it ticks Default. Only an importer or another client writes such values | Keep the raw string on the card for the compare, which keeps ADR-0033's "in any case" rule in the shell |
| V8 | No ink travels in `Fill`. `NoteColour`'s doc states that `onSurface` clears 4.5:1 on every fill and every control, and T108's readers keep taking `onSurface` on a fill. The ticked row's 0.65 dim stays the shell's `tickedOpacity` (ADR-0033 r10) | The ink is the scheme's `onSurface`, now a core value; the guarantee is what a shell needs, and it is stated where the fill is. Moving it would touch about nine widget files for a value equal to a scheme role | `Fill` carries `ink`, and every T108 reader (and B242) takes it |
| V9 | The rules live in a new `core/crates/keepclone-core/src/colour.rs`, free of every `cfg`; the types in `application/messages.rs`; `keepclone_core::theme()` at the root; `api.rs` gains `theme()`, asynchronous (the generator's default) | Pure rules sit at the crate root beside `image.rs` and `server_address.rs`; no `cfg` keeps it in the browser build. Async because it is read once, before `runApp`, as `version()` is (`main.dart:76`) | `application/colour.rs` beside `cards.rs` (native-only neighbours); `theme()` with `#[frb(sync)]` |
| V10 | The wasm binding exports nothing new. `bindings.md` names `theme()` beside the two pure calls a browser shell must load (F099), and the wasm clippy line proves the module compiles for `wasm32` | No browser caller exists; the editor's two pure calls are native-only until F099 by the same reasoning (`bindings.md:566-571`). The cards a worker answers carry their fills, so the page needs no in-frame call | Export `theme` from `keepclone-wasm` now and add a field to `check.mjs`'s verdict |
| V11 | Dart tests read a committed `core/crates/keepclone-core/fixtures/theme.json`, which a Rust test holds equal to `theme()`; `mobile/test/support/` decodes it, as `golden_path.dart` decodes the walks | Widget tests and `KeepcloneApp` tests then draw the real colours, and a change in the core fails in Rust rather than leaving the shell's tests on old values (the golden-path precedent, `doc/toolbox.md:196-205`) | A hand-built `ThemeColours` in `test/support/`, with arbitrary values |
| V12 | Before the Dart rule is removed, the executor records what `note_palette.dart` paints (surface, and the control rounded to 8 bits) for the eleven and the contrast test's grid, both brightnesses, as a committed vector file; a Rust test holds the core equal to it | The contrast claims do not pin exact values: a port with a small arithmetic difference passes them and paints differently. The vectors pin every colour the grid holds | A one-time comparison, logged and not committed |
| V13 | Device frames: the eleven and Default through the sheet; the imported hex and the unreadable value reach the phone through a throwaway writer (for example a colour step in the second-device example), not committed | No shell path writes either value, and AC 4 asks for a device. A committed writer is tool scope this task does not need | Commit a colour step in `second_device`; or host frames only, which rewords AC 4 |
| V14 | `mobile/CLAUDE.md`'s Theming paragraph: its first sentence says the values come from the core and `app_theme.dart` builds the `ThemeData` from them; "take colours from the scheme" is unchanged | Its "seeded, derived from one seed colour" becomes false, and the rule changes for every agent working in `mobile/` | Leave it and name it at the accept |
| V15 | ADR-0038 is not edited. Its "platform glue … the theme" (`doc/adr/0038-one-rust-core-and-a-shell-per-platform.md:294-302`) reads as the theme's tooling and its mode, which stay the shell's under the split settled on 2026-10-18; the executor names it in `50-result.md` as read and left true | `00-RULES.md` asks for every record the change affects to be named; RFC025 authorises P001 only, and this sentence stays true under that reading | A one-phrase revision ("the theme's tooling"), which needs the maintainer's word |

## Analysis

### Where the rules are today

```yaml
mobile/lib/app_theme.dart:
  :21-40   Colors.amber through ColorScheme.fromSeed, both brightnesses;
           dark copyWith(surface: darkGround #17130B, outlineVariant:
           darkHairline #4D4639); light copyWith(outlineVariant:
           lightHairline #D0C5B4). The doc comment :3-19 holds why each
           of the three was chosen
mobile/lib/notes/colour/note_palette.dart:
  :57-89   the eleven, light and dark on one record, Keep's order
  :111-119 surfaceOf: null -> null; table match on upper case; parse;
           _readable
  :137-141 controlSurfaceOf: alphaBlend(onSurface at 0.07, fill)
  :144-158 hexOf, parse (the one place a stored value is read)
  :178-218 _readable and its bisection; :221-231 _reads, _contrast
  :236-253 _darkStart 0.20, 4.5, precision 0.001, step 0.07, the map
mobile/lib/notes/colour/note_colour_sheet.dart:
  :80-84   _isSelected: case-insensitive compare
  :114-124 tiles painted with surfaceOf(swatch.value), report value
mobile/lib/notes/list/selection.dart:123-136  sharedColourOf, upper case
callers:   note_card.dart:313-318, note_editor_screen.dart:729-732,
           :1007-1009, open_note_editor.dart:411, main.dart:166-167
```

The core hands the text verbatim: `Card.colour` (`messages.rs:1473`)
and `Note.colour` (`:2186`), built at `cards.rs:42` and
`editor.rs:1031`. After T112 both read the typed `Note.colour:
Option<String>` instead of the meta map.

### What Flutter computes, which the core must match bit for bit

```yaml
HSLColor.toColor:  rounds each channel to 8 bits
                   (packages/flutter/lib/src/painting/colors.dart:30-45,
                   :323-329), so every fill is an 8-bit colour
Color.alphaBlend:  returns unrounded doubles (sky_engine
                   lib/ui/painting.dart:448-480), so today's control
                   fill is not an 8-bit colour, and _reads measures the
                   unrounded blend
computeLuminance:  WCAG with the 0.03928 threshold (painting.dart:371-391)
Dart .round():     half away from zero, as Rust's f64::round
```

So the port measures the unrounded blend, as Dart does, to choose the
same lightness; it hands the control rounded to 8 bits, which is what a
renderer writes into an 8-bit frame (Risks). `HSLColor.fromColor`'s
hue (`colors.dart:255-272` and `_getHue`) has to be ported exactly; V12's
vectors are what proves it.

### Cost (V2)

A probe in the scratchpad ported `_readable` to Rust and ran it over
32 768 colours (`rustc -O`): 0.88 µs per colour for both brightnesses
together, 1.0 µs unoptimised; 17 253 of them searched in light. A
phone is slower by a small factor; a view of 1 000 notes all wearing
imported colours costs a few milliseconds at open, beside reading
those notes from SQLite. A keystroke rebuilds one card and one note
(`application.rs:419-459`), so microseconds beside an 11-17 ms commit.
No cache.

### The theme before the first frame

`main.dart:87` loads the core's library before `runApp`, and
`version()` already answers from it with no started core
(`core_bindings.dart:64-66`). `theme()` is pure the same way, so the
start screen, drawn while the core starts, is themed from it. It
returns no error: there is nothing that can fail.

### Who else is touched

```yaml
golden-path:   fixtures carry "colour": null only (13 lines), unchanged
               under V1; mobile/test/support/golden_path.dart:406, :465
               decode it as a string and change to NoteColour
core tests:    application_index.rs:468, :654; application_view_follows
               .rs:715; application_editor.rs:550; application_act_on_
               notes.rs:108-109; application.rs:578, :848, :1118, :1121,
               :2116, :2295 assert the text and move to NoteColour.
               The verbatim round trip stays proven at the model by
               T112's tests (T112 30-plan.md:374-375)
dart tests:    colour in note_editor_colour_test.dart (24 lines),
               note_fixture.dart, note_card_collage_test.dart,
               note_card_hairline_test.dart, note_card_metrics_test.dart,
               notes_list_drag_test.dart, notes_list_selection_test.dart,
               selection_test.dart, copy_notice_test.dart;
               KeepcloneApp in theme_mode_test.dart:44, :103 and
               phase_route_test.dart:244, :359, :1613, :1731;
               CoreBindings fakes: test/core/core_client_test.dart
not touched:   core/playground (depends on keepclone-document only,
               paints no note colour); core/bindings/wasm/src; frontend/
```

## Implementation Strategy

**The core.** `src/colour.rs` holds the palette (name, light, dark per
swatch, Keep's order), the two fixed schemes, the readable search, the
control step, and one entry point the card and the note builders call:
the stored `Option<&str>` in, `Option<NoteColour>` out. The table
matches a swatch case-insensitively; any other `#RRGGBB` is a `Shade`;
anything else `Unreadable`. Every reason now in `app_theme.dart:3-19`
and `note_palette.dart`'s doc comments moves with its value: why the
dark ground, why the hairlines, why a table and not a formula, why the
control is the bound, why 0.07, why 0.20.

`messages.rs` gains `NoteColour`, `Fill`, `ThemeColours { light,
dark: SchemeColours, palette: Vec<Swatch> }`, `SchemeColours` (V3's
roles) and `Swatch { name, value, light, dark: Fill }`, where `value`
is what `SetColour` stores for it. Bare names must not collide with a
root name (`tests/root_names.rs`) nor, in Dart, with a name
`package:flutter/material.dart` exports (`Theme`, `ColorScheme`,
`Colors` are taken; `Card` already is, `main.dart:17`). The names are
the executor's within that rule.

`api.rs` gains `theme()`. One regeneration covers every change: it is
the only message change in its commit (`bindings.md:1078-1098`).

**The shell.** `CoreBindings` gains `theme()`. `main` reads it with
the other reads before `runApp` and builds the two `ThemeData` once;
`KeepcloneApp` takes them. `app_theme.dart` turns `SchemeColours` into
a `ColorScheme`, role for role, and adds the palette's
`ThemeExtension` (V6). `note_palette.dart` keeps only the shell's
mechanics: the fill for the brightness being drawn, and a `Color` from
`0xRRGGBB`. The card, the editor, the sheet and the list's shared
colour read `NoteColour`. The `colour` slice gains an edge to `core`
(it names generated types).

**Rejected on the way:**

- A sync call per build (V2).
- Porting Material's colour algorithm, or keeping a seed for the roles
  the core does not read: the 2026-10-18 split fixes the values.
- A colour cache in the core: measured cheaper than the read around it.
- A second set of colour models in Dart beside the generated ones
  (`mobile/CLAUDE.md`, "the seam's vocabulary").
- Changing `SetColour` to take a swatch index: T112's string and its
  64-byte check stay, and an importer still writes any hex.

## Files to Modify

```yaml
core:
  crates/keepclone-core/src/colour.rs:         new: the rules and values
  crates/keepclone-core/src/lib.rs:            mod colour; pub fn theme
  crates/keepclone-core/src/application/messages.rs:  the types; Card
                                               and Note colour fields
  crates/keepclone-core/src/application/cards.rs:42   the reader
  crates/keepclone-core/src/application/editor.rs:1031  the reader
  crates/keepclone-core/fixtures/theme.json:   new (V11)
  crates/keepclone-core/vectors or tests/data: V12's vectors (the
                                               executor picks the path)
  crates/keepclone-core/tests/*.rs:            colour asserts (Analysis);
                                               the new claims
  bindings/flutter/src/api.rs:                 theme()
  bindings/flutter/src/frb_generated.rs:       regenerated
  doc/architecture/application-api.md:         :38-43 the pure calls;
                                               :441-443 "Nothing here is
                                               a pixel"; :464-466 the
                                               colour row; a section on
                                               what a shell paints
  doc/architecture/bindings.md:                :519-571 theme() beside
                                               the pure calls; F099
  doc/slices/application/application.md:       src/colour.rs row
mobile:
  packages/keepclone_core/lib/src/rust/**:     regenerated
  lib/core/core_bindings.dart:                 theme() on the seam
  lib/main.dart:                               read it; ThemeData once
  lib/app_theme.dart:                          scheme from the core; no
                                               seed; the extension
  lib/notes/colour/note_palette.dart:          the brightness pick only
  lib/notes/colour/note_colour_sheet.dart:     palette from the theme;
                                               V7's tick
  lib/notes/list/widgets/note_card.dart:313-318
  lib/notes/list/selection.dart:123-136        V7
  lib/notes/list/notes_list_screen.dart:613-624  the sheet's selected
  lib/notes/editor/note_editor_screen.dart:729-732, :1007-1009
  lib/notes/editor/open_note_editor.dart:408-411
  test/support/:                               theme fixture reader;
                                               golden_path.dart:406, :465
  test/**:                                     as listed in Analysis;
                                               test/notes/colour/
                                               note_palette_contrast_test
                                               .dart leaves (its claims
                                               go to Rust)
  CLAUDE.md:                                   Theming paragraph (V14)
  doc/architecture/settings.md:120-153         the trap's text: values
                                               from the core
  doc/architecture/editor.md:1485-1525         surfaceOf, the test path
  doc/architecture/notes-list.md:430, doc/architecture/pictures.md:180
  doc/architecture.md:52, doc/slices/app/app.md:13
  doc/slices/colour/colour.md, meta.yml:       what it owns now; edge to
                                               core
  doc/slices/list/meta.yml:43-50, editor/meta.yml (the colour edge's why)
  doc/slices/core/core.md:189                  theme() on the seam
records:
  doc/principles/P001-one-core-and-a-shell-per-platform.md:  r3's
        "theming" becomes the theme's tooling and the platform's inputs;
        a sentence that the theme's colours and rules over them are the
        core's; revised: and a dated entry
  doc/adr/0033-note-colour-is-a-hex-rendered-per-brightness.md:  r3's
        and r9's evidence paths; the table's path (:207-208); the
        test's path (:240); binds: gains core/crates/keepclone-core/src/
        colour.rs; revised: and a dated entry saying where the rule is
        computed. No preference claim (r4, r6, r7, r10) changes
read, edited only if false:
  doc/architecture/records.md:84-100, core/doc/architecture/document.md
```

## Task Checklist

1. Check the assumptions below against the tree, T112 landed. A broken
   one is a log line, and one that moves the shape stops the task.
2. At the base, before any edit: the "before" frames (host and
   device); V12's vectors; every role of `AppTheme.light` and `.dark`'s
   `colorScheme`, the three deprecated ones included.
3. Core: `colour.rs`, the types, the readers at `cards.rs` and
   `editor.rs`, `theme()`, the fixture; the claims below; the existing
   colour asserts moved to `NoteColour`.
4. `api.rs` `theme()`; regenerate; regenerate again and see nothing
   move; the bare-name gate line.
5. Shell: the seam, `main`, `app_theme.dart`, the palette's extension,
   `note_palette.dart`, the sheet, the card, the editor, the selection;
   the tests; the slice edge.
6. Docs and records, as listed.
7. The checks below; the "after" frames, compared byte for byte; the
   device frames.

## Claims the tests must prove

Core, under `cargo test`:

- Over every swatch, in both brightnesses, `onSurface` on its control
  clears 4.5:1.
- Every swatch, written in any case, paints Keep's own light or dark
  value and names its place in the palette.
- Text (`onSurface` on the fill) on any colour, the eleven and the
  imported grid, clears 4.5:1; on a control over any imported colour
  too.
- A moved imported colour keeps its hue (within 2 degrees) and
  saturation (within 0.02), and stops within 0.01 of where it starts
  to read, in both brightnesses.
- In light, a colour that already reads paints as sent (`#FFFF00`,
  `#CDE7FF`) and `#0000FF` is lifted to a lighter blue; in dark,
  `#0000FF` paints at lightness 0.20.
- Absent is Default; text that is not `#RRGGBB` is unreadable
  (a short one, a long one, a bad digit, a colour name, empty).
- The core's surface and control for the eleven and the grid, both
  brightnesses, equal what `note_palette.dart` painted at the base
  (V12).
- `theme()` equals the committed fixture (V11).
- Through a session, a note stored with a lower-case swatch, an
  imported hex, an unreadable text and no colour answers its card and
  its note with the matching `NoteColour`.

Shell, under `fvm flutter test`:

- A card and the editor paint the surface of the app's brightness, and
  their controls the control fill; Default and unreadable paint the
  scheme's own.
- The sheet shows Default and the core's palette in its order and
  names, paints each tile with the brightness's surface, ticks as V7
  says, and reports the swatch's stored value.
- The list's shared colour is as V7 says.
- The app's two schemes hold, role for role, the fixture's values.

Once, logged and not committed: the scheme built from the core's values
equals `AppTheme`'s at the base, role for role, in both brightnesses.

Frames: before and after are byte-identical, for the list holding a
note per swatch, Default, `#0000FF`, `#FFFF00` and an unreadable
value; the editor on Fog, Peach, the moved blue and the unreadable
one; the colour sheet; and the start screen; in light and dark. The
"after" fills come from the core's own answers, never typed into a
fake. AC 4's device frames as V13 says.

## Boundaries

- The stored colour: `Option<String>`, verbatim, never normalised. No
  `#RRGGBB` check at a write. `SetColour`'s shape and T112's 64-byte
  check at the facade stay as T112 leaves them.
- What is painted does not change: every fill, control and theme role
  keeps its value; 0.07, 0.20, 4.5 and the 0.001 precision stay.
  ADR-0033's preference claims r4, r6, r7 and r10 are not touched; a
  frame that differs stops the task.
- T108's readers keep their ink and `tickedOpacity` keeps 0.65 (V8).
  B242 is not done here.
- Spacing, typography and touch targets stay in the shell (ADR-0031).
- The theme mode's storage and reading (`settings/theme_choice.dart`,
  `theme_mode_store.dart`) do not change.
- The two `ThemeData` are built once, not in a `build()`:
  `_KeepcloneAppState.build` reruns on every theme-mode change
  (`main.dart:160-177`; trap "A `MaterialApp` rebuild rebuilds the home
  route's page").
- One message change, alone in its commit, one regeneration; nothing
  else touches `messages.rs` or `api.rs` beside it.
- `core/playground/`, `core/bindings/wasm/src/` (V10) and `frontend/`
  are untouched.
- No new crate and no new `pub.dev` package.
- No colour rule left in any shell file: no hex parse, no
  `toUpperCase` compare of colours, no blend, no contrast.
- ADR-0038 and ADR-0031 are not edited (V15).

## Definition of done

Product checks the paths imply (`doc/toolbox.md`):

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd core && cargo clippy --target wasm32-unknown-unknown -p keepclone-wasm -- -D warnings
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate   # twice, md5 around the second
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate 2>&1 | grep 'randomly pick one' | …
cd core && cargo build -p keepclone-flutter
cd mobile/packages/keepclone_core && fvm flutter test
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
cd mobile && fvm flutter test tool/measure/core_version_test.dart
cairn arch check
cd core && cargo ndk -t arm64-v8a -t x86_64 -o ../mobile/android/app/src/main/jniLibs build --release -p keepclone-flutter
cd mobile && fvm flutter build apk --debug    # the device frames
```

### Assumptions about the tree at `4574eefc`

- A1. Only `note_palette.dart` computes a note's colour, and only
  `app_theme.dart` seeds: `grep -rn "alphaBlend\|HSLColor\|computeLuminance\|fromSeed\|Color(0x" mobile/lib`
  names those two files alone (`app_theme.dart:23-36`).
- A2. `surfaceOf` and `controlSurfaceOf` are called in `lib/` only at
  `note_card.dart:313, :318`, `note_editor_screen.dart:729, :732` and
  `note_colour_sheet.dart:121`.
- A3. A note's colour text is read in `lib/` only at `selection.dart:128`,
  `note_card.dart:313`, `open_note_editor.dart:411` (read at
  `note_editor_screen.dart:729, :1009`).
- A4. `AppTheme` is read in `lib/` only at `main.dart:166-167`.
- A5. `Card.colour` is `messages.rs:1473`, `Note.colour` `:2186`;
  `Command::SetColour` `:72-75`, `NoteAction::SetColour` `:746-749`.
- A6. `api.rs` has two `#[frb(sync)]` pure calls (`:48`, `:62`) and
  `version()` (`:32`); the seam is `core_bindings.dart:21-81`; the
  library is loaded before `runApp` (`main.dart:87`).
- A7. `messages.rs` is free of every `cfg` and document type
  (`application-api.md:51-58`), and the generator reads `crate::api`
  and `application::messages` only (T112 30-plan.md:484-486).
- A8. The golden-path walks carry `"colour": null` and no other colour
  (13 lines across six files).
- A9. Flutter is 3.41.9 (`mobile/.fvmrc`), with the arithmetic quoted in
  Analysis.
- A10. No name in `package:flutter/material.dart` equals the new type
  names the executor picks.
- A11. The playground depends on `keepclone-document` alone
  (`core/playground/Cargo.toml`) and the wasm binding exports no
  message (`core/bindings/wasm/src/lib.rs`).
- A12. `ColorScheme.fromSeed` sets `background`, `onBackground` and
  `surfaceVariant` (`color_scheme.dart:458-461`); I expect `background`
  to equal `surface` and `onBackground` `onSurface` in both of
  `AppTheme`'s schemes; the app reads none of the three.
- A13. The `colour` slice may reach nothing
  (`mobile/doc/slices/colour/meta.yml`), and `list` and `editor` reach
  it through both of its files.
- A14. No test outside those listed in Analysis builds a colour or a
  `KeepcloneApp`.

### Resting on T112 (its `30-plan.md`, not landed at `4574eefc`)

- T1. `keepclone_document::Note` carries `colour: Option<String>`,
  verbatim ("The model", :200-206; the rules table, :215).
- T2. A colour register holding something that is not text reads
  `None` (V5, :32), so it reaches T122 as Default.
- T3. `SetColour` keeps `Option<String>`; the 64-byte check sits at the
  facade's colour command (V6, :33; "What the next tasks get",
  :436-438).
- T4. T112 leaves `messages.rs` and the bindings unchanged (:43-58), so
  T122's is the one message change.
- T5. T112's tests prove any colour text reads back verbatim
  (:374-375); T122's core tests stop asserting the text at the card.
- T6. T112 adds no colour type to the core (:400-401); `NoteColour` is
  vocabulary for the shell, and the stored field stays a string.

## Risks

- **The control's rounding.** Today the control fill reaches the
  renderer unrounded (Analysis); the core hands it rounded to 8 bits.
  A renderer that writes an 8-bit frame rounds to the nearest level,
  so the frames should match; a frame that differs by one level in a
  control is what would show it. Then the executor stops and reports:
  carrying the control as floats is a message change of its own.
- **The port's arithmetic.** A hue or rounding detail ported wrong
  passes the contrast claims and paints another shade. V12's vectors
  show it.
- **`pow` per target.** Rust's `f64::powf` on `wasm32` is not the
  platform's `libm`, so a colour at the exact edge of 4.5:1 could land
  one search step apart in a browser. Native vectors cannot show it;
  F099 inherits the note in `bindings.md`.
- **Deprecated roles** (V4, A12): a `background` that differs from
  `surface` shows in the parity check, and changes a snackbar's action
  colour if dropped.
- **Serial merge point.** F157 (ready) and F155, F158, B223, F123
  (backlog) touch `messages.rs` or `api.rs`; whichever lands second
  regenerates (`bindings.md:1078-1098`).
- **Test churn.** About fifty Dart lines and a dozen Rust asserts move
  from text to `NoteColour`; a test that now passes a fill the fake
  made up proves only the shell's plumbing, which is why the rule's
  claims are in Rust and the frames come from the core's answers.
