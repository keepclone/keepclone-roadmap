# Log — T122

## 2026-10-19, preparation under the v2.1 lead

- Today's control fill is not an 8-bit colour. Flutter 3.41's
  `Color.alphaBlend` returns unrounded doubles, and `_reads` measures
  that unrounded blend, while every fill goes through
  `HSLColor.toColor` and is rounded to 8 bits. So the core's port has
  to measure the unrounded blend to pick the same lightness, and the
  control it hands over is rounded; the plan's first risk.
- Measured, not assumed: a Rust port of the readable search, in the
  preparer's scratchpad and not kept, costs 0.88 µs per imported colour
  for both brightnesses (release, x86 host, 32 768 colours). That
  settled V2: the fills travel on every card and note, with no cache.
- `ColorScheme.fromSeed` sets the three deprecated roles too; the app
  reads none, the framework reads `background` in the snackbar and the
  stepper. That is why V4 rests on a parity check.
- T108 was done before this preparation; its rule (which ink a reader
  on a fill takes) is left in the shell under V8, with the guarantee
  written where the fill is.
- 2026-10-19 lead: read the veto table, Boundaries and Definition of done; no override. V1 to V3 carry RFC025 e's answer (the colour rules and the fixed theme values move into the core). V15: ADR-0038's 'platform glue … the theme' is read as the theme's tooling and mode, which stay in the shell, so ADR-0038 is not revised; the lead's reading, named for the maintainer at the accept. The P001 r3 and ADR-0033 path edits are RFC025's and the criterion's. V7's small visible change (a selection mixing two unreadable values ticks nothing instead of Default) is noted. Set ready; launches after T112 lands with its T1 to T6 re-checked, and changes the messages, so no other message change runs beside it.
- 2026-10-19 lead: launched in slot agent2 from 3fc379f0 after U023's message change landed. Override of V13, the lead's decision: the emulator is held by F157, so the before/after frames come from a throwaway widget test over the real screens (as T108 and B197 did), byte-identical before and after on every swatch and Default; the device frames through the sheet go in 50-result.md as a step for the next device batch. The board warns the plan predates T112's result: the executor re-checks T1 to T6 against 3fc379f0 first.

## 2026-10-19, execution in agent2 from 3fc379f0

### The plan re-checked against 3fc379f0, before the first edit

`4574eefc..3fc379f0` is T112 (three commits) and U023 (one). Nothing
under `mobile/` changed but `doc/architecture/editor.md`.

```yaml
T1 typed colour:     held. keepclone_document::Note.colour:
                     Option<String> (model.rs:789)
T2 non-text reads None: held. loro/registers.rs:124-126, and its test
                     a_colour_absent_or_not_text_reads_as_default...
T3 SetColour:        held. Option<String>; the 64-byte check at
                     application/notes.rs:17-84
T4 no message change: held for T112. U023 changed doc comments in
                     messages.rs only (MoveNote, Note.updated_at)
T5 verbatim proven:  held. registers.rs:305 any_colour_text_reads_back_
                     verbatim
T6 no colour type:   held
lines moved:         Card.colour messages.rs:1478 (was 1473), Note.colour
                     :2191 (was 2186); cards.rs:42 and editor.rs:1031
                     now read note.colour.clone()
A1-A4:               held; the grep names app_theme.dart and
                     note_palette.dart only, the callers are where the
                     plan says
A11:                 held; the playground depends on keepclone-document
                     alone
A12:                 half held. background == surface and onBackground
                     == onSurface in both schemes. surfaceVariant does
                     not equal surface (light #EDE1CF against #FFF8F2,
                     dark #4D4639 against #17130B). Neither the app nor
                     Flutter 3.41's material library reads surfaceVariant
                     outside a doc comment (banner.dart:191), and the
                     framework's three reads of background (snack_bar,
                     stepper, linear progress) get surface, which is the
                     same value. So V4 stands: none of the three is
                     carried; the frames are the check
roles:               46 non-deprecated roles per brightness, not 45
```

The design still fits; nothing stops the task.

### Before any edit

- V12's vectors: `core/crates/keepclone-core/vectors/note_colours.json`,
  written by a throwaway test over the base `note_palette.dart`: 1 023
  colours (the eleven, the contrast test's 1 008-colour grid, four
  named), surface and control (rounded to 8 bits), both brightnesses.
- The 46 roles and the three deprecated ones of `AppTheme.light` and
  `.dark`, dumped by the same test; they are the core's fixed values.
- The "before" frames, from a throwaway widget test over the real
  screens (list, editor on five colours, the sheet over four, the start
  screen stopped and slow), light and dark: 24 PNGs, in the
  scratchpad until the comparison.

### Stopped at the frames: the control's rounding moves its rim

The plan's first risk happened. Stopped here, as the lead's launch
entry and the plan's Risks say; nothing after the frames is done.

```yaml
frames:      artifacts-076adcdd/ (before/, after/, the throwaway test as
             T122-frames_test.dart.txt, the core's answers it read,
             frames-compare.txt, editor-fog-dark-compare.png)
identical:   12 of 24. Both lists (every swatch, Default, #0000FF,
             #FFFF00, unreadable), the editor on the unreadable note,
             the sheet over a Default note, the start screen stopped
             and slow, light and dark
differ:      12 of 24. The editor on Fog, Peach, #0000FF and #fff8b8,
             and the sheet over three coloured notes, light and dark
how:         176 to 502 pixels a frame, each by 1 level of 255, every
             one on the rim of a round control (pills and circles):
             the anti-aliased edge where the control meets the note.
             The control's flat fill is the same value in both (#336C7E
             on dark Fog), and so is every note surface and every theme
             role. In the sheet frames the same rims sit under the
             scrim
why:         before, the shell handed Flutter the control as the
             unrounded blend (Color.alphaBlend returns doubles); the
             renderer rounds the flat fill to the nearest level, but
             blends the edge's coverage from the unrounded value. The
             core hands the control rounded to 8 bits (a u32), so the
             edge blends from the rounded one
```

Two ways on, for the lead (neither taken):

| | Way | For | Against |
|---|---|---|---|
| A | Carry the control unrounded: three f64 channels on `Fill` (or the blend's inputs) | Frames byte-identical; the plan's boundary holds as written | A second message change; `f64` is not `Eq`, so `Card`, `Note`, `Reply` and every type holding them lose `Eq` (or the field takes a wrapper); more surface for a difference no one can see |
| B | Accept the rounded control | No further change; one 8-bit value per fill is what a browser shell paints too, so Android and web agree to the pixel | The control's rim moves by 1 level of 255; the lead's "not even one level" rule needs the maintainer's word |

Recommendation: B. The flat fill, every surface and every theme role
are byte-identical; only anti-aliasing on the rim moves, by the
smallest step a frame holds.

### Where the work stands (commits on refactor/T122-note-colours-from-the-core)

```yaml
6732231f core and bindings: colour.rs (the rules, the palette, the two
         fixed schemes), NoteColour / Fill / ThemeColours / Swatch /
         SchemeColours in messages.rs, Card.colour and Note.colour as
         Option<NoteColour>, theme() in lib.rs and api.rs, the
         regenerated binding, the vectors and fixtures/theme.json
076adcdd mobile: the seam's theme(), main reads it before runApp,
         app_theme.dart builds both schemes role for role with no
         seed, NotePaletteTheme on each ThemeData, note_palette.dart
         holds no rule, the card, editor, sheet and selection read
         NoteColour, the tests, the slice edges
not done: the docs and records (P001 r3, ADR-0033, application-api.md,
         bindings.md, mobile/CLAUDE.md, settings.md, editor.md, the
         slice pages), 50-result.md, the wasm clippy line, the
         package's own test, tool/measure, cargo ndk and the APK
```

Checks run on 076adcdd's tree:

```yaml
cargo test --no-fail-fast:    2208 passed, 0 failed, 64 ignored
cargo clippy --all-targets:   clean
cargo fmt --check:            clean
fvm flutter test:             2439 passed
fvm flutter analyze:          no issues
fvm dart format .:            4 files formatted, then committed
cairn arch check:             no findings
generator, second run:        all 9 generated files hash the same
bare-name collision line:     prints nothing
```

What the plan did not say, met on the way:

- `NoteColour` came out of the first generation as an opaque handle:
  an enum with data needs its line in
  `core/bindings/flutter/src/third_party/.../messages.rs`, the trap
  the bindings page names. Added; the second generation bound it as
  a freezed class.
- `note_colour` is public at the crate root beside `theme`. Used only
  by the native card and note builders, it was dead code in the wasm
  build, and `colour.rs` stays free of every `cfg` (V9). The root
  export keeps it live on both targets; a shell never needs it.
- The rounded control is not always above 4.5:1. Over an imported
  colour the rule's unrounded control clears 4.5:1, but the 8-bit
  control a frame holds falls to 4.48-4.50:1 for 88 of the 1 012
  imported colours in light and 13 in dark (none of the eleven; the
  lowest is 4.482 in light, 4.488 in dark). This was so
  before the task as well: the renderer rounds the same way. The
  core's test claims the unrounded control, and `NoteColour`'s doc
  says the rounded one can be 4.48:1. Not fixed here: fixing it
  changes what is painted.
- The `app` slice gained an edge to `colour` (the root builds the
  palette's `ThemeExtension`), and `colour` an edge to `core`.
- `CoreHarness` and the list tests' own pumps draw under the app's
  theme from the fixture, because the colour sheet reads the palette
  from the theme.
- Dart's `toUpperCase` is full Unicode and the core's match is ASCII
  only, so a text such as `#ﬀf475` (a ligature) could have matched a
  swatch before and is unreadable now. No writer emits it.
- 2026-10-19 lead: the executor stopped at the frames: 12 of 24 pairs differ by one level out of 255 on 176 to 502 anti-aliased rim pixels of round controls, because the core hands the control fill over as 8-bit where Flutter blended an unrounded double before; every flat fill, note surface and theme role is identical. Lead's decision, not reviewed: option B, accept the rounded control (option A would put f64 channels in the messages and cost Eq on Card, Note and Reply). No fill the maintainer chose moves and no written rule changes; the frames and editor-fog-dark-compare.png under artifacts-<sha>/ are for the maintainer to see at the accept, and a veto becomes a follow-up. The finding that the rounded control on screen reads under 4.5:1 for 88 imported colours in light and 13 in dark (lowest 4.482:1), already true before this task, is filed apart. F157 landed on main.dart and core_bindings.dart: the executor rebases onto 3a863672 before the review.

## 2026-10-19, continued under the lead's option B

- **A count above was wrong.** The frames split 10 identical and 14
  differing, not 12 and 12: the editor has five colours, four of them
  coloured, so 8 editor frames differ, and 6 of the 8 sheet frames.
  The lead's entry repeats the 12. What differs and why stands as
  written: only round-control rims, one level, at anti-aliased edges.
- The frames now live in `artifacts-f8daf89d/`, rendered once at the
  final tip; `artifacts-076adcdd/` is removed. The "after" frames are
  byte-identical to the ones rendered at 076adcdd, and the "before"
  frames are the ones from 3fc379f0: 3a863672 changed no file under
  `mobile/lib/notes/`, `app_theme.dart` or `core/`.
- The docs and the records were written as the plan lists them, plus
  `doc/toolbox.md` (the vector and theme files beside the golden-path
  walks; what `core_version_test.dart` asks).
- `tool/measure/core_version_test.dart` gained a test that asks the
  real library's `theme()` through `GeneratedCoreBindings`, the seam
  `main` reads, and holds it equal to the fixture the widget tests
  draw under. Nothing else checked that path without a device.
- Rebase onto 3a863672: one conflict, `mobile/lib/main.dart`, in two
  places. Kept both sides: F157's mover and upload relay
  (`_moverOver`, `uploads.watching(core)`, `onOpened`) and this task's
  `bindings.theme()` in the same `.wait` and the two themes on
  `KeepcloneApp`. `core_bindings.dart`, `core_client_test.dart`,
  `phase_route_test.dart`, `theme_mode_test.dart`, the app slice's
  `meta.yml` and `core.md` merged by themselves. The branch name is
  unchanged.
- 2026-10-19 lead: review round 1, exit back, 2 findings (lib.rs:123-133 the colour doc block sits under the image doc comment, so the image re-export lost its doc and the colour export carries the picture text; mobile/doc/architecture/auth.md:235 'its tertiary, seeded from amber' is no longer true), 1 nit (tool/measure's SchemeColours equals names no role on failure); no RFC; the reviewer ran every probe, the device step included, and re-rendered both frame sets itself. V15 for the maintainer at the accept: ADR-0038:300-303 lists 'the theme' under the shell's platform glue; true as tooling and mode, false as values; a one-phrase revision is theirs to word.

## Review round 1

Answer to review round 1. Each fix is folded into its own commit
(replayed with `cherry-pick -n` on a temporary branch, then
`git branch -f`). The branch name is unchanged and the new tip is
`a7eca633`: `e7260864` core, `4979e663` mobile, `45c3eb9b` docs,
`a7eca633` test.

- **`lib.rs`, the picture doc on the colour export:** moved. The colour
  doc now sits on `pub use colour::{note_colour, theme}` and the picture
  doc on `pub use image::{…}`, in `e7260864`. The change is a doc
  comment only; a generator run moved 0 lines.
- **`auth.md:235`, "`tertiary`, seeded from amber":** reworded: the
  scheme is a fixed core value. Grepping for "seeded", "amber" and
  "fromSeed" also found the same false claim in two code comments,
  `connect_screen.dart:614` and `sync_status_action.dart:113`. I
  reworded both in the docs commit `45c3eb9b`. The other hits are true:
  "the amber scheme's own" values in `colour.rs` and `settings.md`, and
  the selection's "tick is seeded".
- **Nit, the measure test compared whole `SchemeColours`:** it now
  compares `rolesOf(...)` maps and `describedPalette(...)` lines from
  `theme_fixture.dart`. A mutation (the light roles compared with the
  dark fixture) failed with "at ['primary'] is <7821835> which does
  not equal <15319404>"; reverted.
- Frames re-rendered at `a7eca633`, in `artifacts-a7eca633/`. The
  "after" set is byte-identical to the one at `f8daf89d`, and the split
  is still 10 identical and 14 off by one level on round-control rims.
- Checks at `a7eca633`: `cargo fmt --check` clean, `cargo clippy
  --all-targets -- -D warnings` clean, `cargo test --no-fail-fast`
  2208 passed, 0 failed, 64 ignored; `cairn arch check` and `cairn adr
  check` no findings; `fvm flutter analyze` no issues; `fvm dart format
  .` 0 changed; `fvm flutter test` 2470 passed; `tool/measure`
  version and theme 2 passed, start over 1 passed.
- 2026-10-19 lead: re-check round 2 at a7eca633, exit accept, 0 findings. For the maintainer at the accept: the frames under artifacts-a7eca633/ (flat fills identical; round-control rims one level off, the lead's decision B); the P001 r3 and ADR-0033 revisions named in 50-result.md; ADR-0038's 'the theme' phrase (V15) left unedited, theirs to word; the device step was run by the reviewer on the emulator. Accepted by the lead.
- 2026-10-19 lead: the accept's cross-check found no commit with the 'Closes T122' footer; the lead moved the body's trailing 'T122' of the core commit into a footer and rebuilt the branch on it. Tree byte-identical to 3df81911 (git diff empty); the hashes are now e7260864, 4979e663, 45c3eb9b, a7eca633 and the artifacts directory is renamed to the tip. A message change only, not a change to the work.
