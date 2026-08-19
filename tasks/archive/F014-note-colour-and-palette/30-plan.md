# Plan

## Analysis

### What exists today

```yaml
record:
  frontend/lib/notes/data/notes_table.dart:      no colour column
  frontend/lib/notes/domain/note.dart:           no colour field
  frontend/lib/notes/domain/note_snapshot.dart:  no colour in the payload
  frontend/lib/notes/domain/note_record_handler.dart:31-42:
    payloadFields lists ten fields; supportedGeneration is 1
writes:
  note_service.dart:164-175:  togglePinned / toggleArchived read the note,
                              flip, and go through _write
  note_service.dart:656-678:  _write takes title / pinned / archived, all
                              "null means leave alone", then _writeThenQueue
  note_repository.dart:240-254: update() with the same three, and a comment
                              saying trash state is deliberately not among
                              them -- one nullable parameter cannot say both
                              "leave it alone" and "clear it"
  note_service.dart:498-530:  _writeConflictCopy builds a NoteSnapshot field
                              by field
render:
  note_card.dart:             Card(margin:) -> InkWell -> Padding -> Column
                              of three rows; NoteCardGeometry holds every
                              number, note_card_metrics.dart predicts the
                              height from them
  trashed_note_card.dart:43:  a plain Card, fixed 220 tile, no labels
  note_editor_screen.dart:195-286:
                              Scaffold + AppBar(backgroundColor:
                              AppTheme.editorAppBarBackground) + body +
                              _StripSurface(painted:) at the bottom
  app_theme.dart:60-77:       barSurface() and editorAppBarBackground(),
                              the two ends of one statement
  note_colour_sheet.dart:     a sheet that says "Note colours are not built
                              yet", deliberately empty (F003)
  editor_bottom_bar.dart:191-206:
                              _ColourButton, which opens it and takes no
                              colour and reports nothing
```

### What the shape of the change follows from

- **The eleven and their darks are one table, not two lists.** A record per
  swatch carrying name, light value and dark value. Two parallel lists is
  the drift this is most likely to die of.
- **The row stores the raw string, and the reader parses at render time.**
  That is what makes "a non-hex value renders uncoloured and survives a
  re-push unchanged" fall out rather than be built: nothing normalises it on
  the way in, so nothing can lose it on the way out. `colour` is a *known*
  payload field, so ADR-0026 §3's unknown-field carry-through does not cover
  it — the column is what carries it.
- **Colour cannot go through `NoteRepository.update`.** Default is a real
  value, so a `String? colour` parameter would mean both "leave it alone"
  and "clear it" — the exact reason the file already gives for keeping trash
  state out. It gets its own method, the way `trash` and `restore` did.
- **Colour is a `Card.color`, never a row.** `F054`'s prediction walks the
  card's rows; a surface adds none, so `NoteCardGeometry` and
  `note_card_metrics.dart` do not move at all. That is a boundary below, and
  a test.

## Implementation Strategy

### The palette lives in `core/theme/`

`frontend/CLAUDE.md`: "`lib/core/theme/app_theme.dart` is where colors are
decided, and the only place they are." A new file beside it,
`core/theme/note_palette.dart`, rather than a table inside the notes slice —
so the rule stays literal and `app_theme.dart` does not grow a second
subject. The notes slice may reach `core` (`cairn context`), so nothing
about the slice boundaries moves.

```dart
/// One of the eleven colours a note can be given, and how it renders.
class NoteSwatch {
  const NoteSwatch({required this.name, required this.value,
                    required this.light, required this.dark});
  final String name;    // 'Coral', for the semantics label
  final String value;   // '#FAAFA8' — what is stored, in either brightness
  final Color light;    // what value denotes, parsed
  final Color dark;     // Keep's own dark value for this swatch
}

abstract final class NotePalette {
  static const swatches = <NoteSwatch>[ ... eleven ... ];

  /// The surface a note of [colour] paints in [brightness], or null when it
  /// has none — or carries a value this build cannot read.
  static Color? surfaceOf(String? colour, Brightness brightness);

  /// The step a bar over that note paints, the way [AppTheme.barSurface] is
  /// a step over `surface`.
  static Color barSurfaceOf(Color noteColour);
}
```

**The eleven, Keep's own values.** Light is what is stored; dark is what the
table renders in dark. These are the values to ship; recorded here so the
executor does not go looking for them:

| Name | Light (stored) | Dark |
|---|---|---|
| Coral | `#FAAFA8` | `#77172E` |
| Peach | `#F39F76` | `#692B17` |
| Sand | `#FFF8B8` | `#7C4A03` |
| Mint | `#E2F6D3` | `#264D3B` |
| Sage | `#B4DDD3` | `#0C625D` |
| Fog | `#D4E4ED` | `#256377` |
| Storm | `#AECCDC` | `#284255` |
| Dusk | `#D3BFDB` | `#472E5B` |
| Blossom | `#F6E2DD` | `#6C394F` |
| Clay | `#E9E3D4` | `#4B443A` |
| Chalk | `#EFEFF1` | `#232427` |

Default is the twelfth tile and is not a swatch: it is the absence of one,
stored as `null`.

**`surfaceOf` resolves in three steps**, and the order is the whole rule:

```yaml
1. colour is null                    -> null            (Default)
2. colour matches a swatch's value   -> its light or dark from the table
3. colour parses as #RRGGBB          -> light: verbatim
                                        dark:  derived
4. anything else                     -> null            (renders uncoloured)
```

Matching at step 2 is case-insensitive on the hex digits, so a writer that
emitted lower case still gets the table. Writers here emit upper case.

**The derivation at step 3** is `HSLColor` from `package:flutter/painting.dart`
— no dependency, and `material_color_utilities` stays transitive. Keep the
hue and the saturation, take a dark lightness. It does not have to reproduce
Keep's darks (the table is what does that); it has to be *sensible*, which is
three properties a test can hold it to:

```yaml
lightness: within [0.18, 0.30]
hue:       within 2 degrees of the source
contrast:  onSurface over it clears 4.5:1 in the dark scheme
```

Pick the constant lightness as the median HSL lightness of the eleven table
darks and say so in the doc comment, so the number has a reason rather than
a taste behind it.

**`barSurfaceOf`** blends toward `onSurface` at a small alpha. One expression
for both brightnesses, and it is correct in both for a reason worth writing
down: `onSurface` is dark in the light scheme and light in the dark one, so
blending toward it darkens the step in light and lifts it in dark — which is
the direction Material states elevation in each. Choose the alpha so the
resulting luminance step is comparable to the one the uncoloured editor
already spends between `surface` and `barSurface`; the gate is a test
(below), not a judgement call at the keyboard.

### Everything else follows from that

```yaml
row:      a nullable text column; the string exactly as given
payload:  'colour' emitted only when set, read as a String when it is one
service:  setColour(noteId, colour), which reads first and returns early
          when nothing changes — the sheet applies live, so a tap on the
          swatch already chosen must not queue a version
card:     Card(color: NotePalette.surfaceOf(...)), and nothing else
editor:   Scaffold + AppBar + strip all resolve off the same note colour
sheet:    Default plus eleven, current one checked, applies on tap, stays up
```

### Shapes rejected

- **A `NoteColour` value type parsed at the data boundary.** It would make
  the non-hex case a parse failure to handle in three places, and it would
  have to keep the original string beside the parsed value to re-emit it
  verbatim — which is the raw string, plus ceremony.
- **Colour as a fourth parameter on `NoteRepository.update`.** Covered
  above: it cannot express Default.
- **A `noteColour` field on `ThemeData` / a scoped `Theme` over the editor.**
  Tempting, and it would recolour the two bars without touching them. It
  also recolours every dialog, sheet, snackbar and pushed route the editor
  opens, including the palette sheet itself — a sheet whose swatches sit on
  the colour they are offering is unusable. Passing the colour to the three
  places that want it is smaller and says what it means.
- **Bumping the payload generation.** Additive, round-trippable, no coupling
  to existing fields: ADR-0026 §3 is exactly this case, and §5 says bump
  rarely.

## Files to Modify

```yaml
frontend/lib/core/theme/note_palette.dart:        NEW — the eleven, the pair
                                                  table, the derivation,
                                                  surfaceOf and barSurfaceOf
frontend/lib/core/theme/app_theme.dart:           barSurface and
                                                  editorAppBarBackground take
                                                  an optional note colour and
                                                  resolve off it when given
frontend/lib/notes/data/notes_table.dart:         nullable `colour` column,
                                                  with why it is a string
frontend/lib/notes/data/note_repository.dart:     _toNote, snapshotOf and
                                                  replace carry it; new
                                                  setColour(noteId, colour)
frontend/lib/notes/domain/note.dart:              String? colour
frontend/lib/notes/domain/note_snapshot.dart:     field, toJson, fromJson
frontend/lib/notes/domain/note_record_handler.dart:
                                                  'colour' in payloadFields
frontend/lib/notes/domain/note_service.dart:      setColour; the conflict
                                                  copy carries the colour
frontend/lib/notes/domain/editor_session.dart:    setColour delegate, beside
                                                  togglePinned
frontend/lib/notes/presentation/note_editor/widgets/note_colour_sheet.dart:
                                                  the real sheet
frontend/lib/notes/presentation/note_editor/widgets/editor_bottom_bar.dart:
                                                  _ColourButton takes the
                                                  current colour and reports
                                                  a choice
frontend/lib/notes/presentation/note_editor/note_editor_screen.dart:
                                                  Scaffold, AppBar and strip
                                                  wear it; the button wired
frontend/lib/notes/presentation/notes_list/widgets/note_card.dart:
                                                  Card(color:), tint cleared
frontend/lib/notes/presentation/trash/widgets/trashed_note_card.dart:
                                                  the same
frontend/doc/architecture/editor-screen.md:       replace "the palette sheet
                                                  is empty on purpose"; the
                                                  coloured-chrome rule
frontend/doc/architecture/notes-list.md:          colour is a surface and is
                                                  deliberately not an input
                                                  to the prediction
frontend/doc/architecture/trash.md:               the trashed card is
                                                  coloured too
doc/adr/0032-*.md:                                NEW — see below
doc/adr/README.md:                                its row
doc/architecture.md:                              the wire section gains the
                                                  field (00-RULES: an ADR is
                                                  never written alone)
```

### The ADR

This decision outlives the task: `U004` has to translate into it, `F023`
opens the sheet it defines, and the two-brightness rule is the thing a later
reader will otherwise re-derive wrongly. So it is recorded, per
`instructions.md`'s "a decision whose reach outlives the task becomes an
ADR".

```yaml
title:   A note's colour is a hex on the record, rendered per brightness
area:    system      # it is a payload field other clients read; the
                     # maintainer confirms this against doc/areas.yml
decides:
  - the record stores one hex, the light value, and never a name
  - the eleven this app offers render from a light/dark pair table
  - any other hex is derived rather than rejected
  - a value that is not #RRGGBB renders uncoloured and is carried through
  - the palette is Keep's eleven plus Default
refines:      [ADR-0018]
depends_on:   [ADR-0026]
```

Claim kinds honestly: which swatches to offer and how far the colour reaches
are the maintainer's preference calls and are typed as such — `00-RULES.md`
makes that the difference between an agent re-deriving them later and
escalating.

## Task Checklist

1. `core/theme/note_palette.dart`: the eleven, `surfaceOf`, the derivation,
   `barSurfaceOf`. Unit tests first — it is pure and has no widget in it.
2. `notes_table.dart` gains the column; run `build_runner`.
3. `note.dart`, `note_snapshot.dart`, `note_record_handler.dart`: the field
   through the model, the payload and `payloadFields`.
4. `note_repository.dart`: `_toNote`, `snapshotOf`, `replace`, `setColour`.
5. `note_service.dart`: `setColour` with the unchanged-value early return;
   `_writeConflictCopy` carries `colour`. `editor_session.dart` delegates.
6. `note_card.dart` and `trashed_note_card.dart`: `Card(color:)`, tint
   cleared. Assert the prediction is unmoved before going further.
7. `app_theme.dart` and `note_editor_screen.dart`: the whole screen wears
   it, the scrolled-under step derived off it.
8. `note_colour_sheet.dart` and `editor_bottom_bar.dart`: the real sheet,
   applying live and staying open.
9. The contrast test, over the eleven × both brightnesses.
10. Docs, then the ADR, then `doc/architecture.md` in the same pass.
11. The done gate below.

## Boundaries

- **`NoteCardGeometry` and `layout/` do not change.** Colour is a surface
  and adds no row; a number that entered `note_card_metrics.dart` because of
  this task is a defect, and the symptom is cards drawn on top of each other
  (ADR-0031). `git diff --name-only -- frontend/lib/notes/presentation/notes_list/layout/`
  must come back empty.
- **`NoteRepository.update` keeps its three parameters.** Colour goes
  through `setColour`. The comment in that file says why, and it now applies
  to two fields instead of one.
- **`schemaVersion` stays at 1**, per the policy already written into
  `app_database.dart`: there is no install worth migrating, and a local
  database predating the column is deleted rather than upgraded. Do not
  write a `MigrationStrategy`.
- **`supportedGeneration` stays at 1 and the payload format is not bumped.**
  Additive per ADR-0026 §3.
- **No new `pub.dev` dependency.** `HSLColor` is in
  `package:flutter/painting.dart`; `material_color_utilities` is transitive
  and stays transitive.
- **Nothing in the backend.** `content_json` is opaque (ADR-0001) and the
  colour is inside it. No endpoint, no column, no test there.
- **`F023`'s multi-select is not built here.** The sheet is made reusable —
  it takes the current colour and reports a choice — and nothing on the
  notes list calls it. Do not add a selection bar, a long press, or a batch
  write.
- **`tool/golden_path_check.py` is not touched.** It names the columns it
  reads (`SELECT id, title, pinned, trashed_at FROM notes`) and none of them
  moves; colouring a note is not on the golden path.
- **No background-image entry in the sheet**, not even disabled. Out of
  scope by the Goal.
- **No `Color` literal in a widget.** The eleven exist in
  `note_palette.dart` and nowhere else — `frontend/CLAUDE.md`, Theming.
- **`_withLabels` and the list query shape stay as they are.** The colour
  arrives on the note row that query already returns.

## Definition of done

```sh
cd frontend && fvm dart run build_runner build --delete-conflicting-outputs
cd frontend && fvm dart format .
cd frontend && fvm flutter analyze          # no issues
cd frontend && fvm flutter test             # all green
cairn arch check                            # no findings

# the boundary above, mechanically
git diff --name-only -- frontend/lib/notes/presentation/notes_list/layout/
                                            # returns nothing

# no colour decided outside the one place colours are decided
grep -rn "Color(0x" frontend/lib/notes/    # returns nothing

# the placeholder is gone
grep -rn "not built yet" frontend/lib/notes/presentation/note_editor/
                                            # returns nothing
```

The tests that have to exist for "all green" to mean anything:

```yaml
core/note_palette_test.dart:
  - a swatch's stored value renders its table light in light, its table dark
    in dark
  - the same value in lower case still finds the table
  - a hex outside the table derives: lightness in [0.18, 0.30], hue within
    2 degrees of the source
  - null renders null; 'rgb(1 2 3)', '#FFF', '' and a non-string all render
    null and throw nothing
core/control_chrome_contrast_test.dart:          (extended)
  - onSurface over each of the eleven, both brightnesses, >= 4.5:1
  - onSurface over each derived dark of the eleven, >= 4.5:1
  - barSurfaceOf is a visible step off every one of the eleven, in both
    brightnesses, and its luminance delta is comparable to the uncoloured
    surface -> barSurface step
notes/note_service_test.dart:
  - setting a colour writes the row and queues one version
  - setting the colour it already has writes nothing and queues nothing
  - clearing to Default stores null and queues a version
  - a conflict copy of a coloured note is coloured
sync/... (beside the existing note payload tests):
  - a colour round-trips through toJson/fromJson
  - an absent colour reads as null and is not emitted
  - a non-hex value round-trips verbatim through read and re-push
  - 'colour' is in payloadFields, so it is not carried as an unknown field
notes/note_card_test.dart:
  - the card paints the note's colour, and the label chips do not paint an
    opaque fill over it
notes/note_card_metrics_test.dart:                (one case added)
  - a coloured card and an uncoloured card with the same content predict and
    measure the same height
notes/trash_screen_test.dart:
  - a trashed coloured note's card paints its colour
notes/editor_bottom_bar_test.dart:
  - the colour button opens the sheet; tapping a swatch reports that value;
    tapping Default reports null; the sheet is still up afterwards
notes/note_editor_screen_test.dart:
  - the Scaffold, the app bar and the bottom strip all resolve off the
    note's colour, and the strip's painted state is still a step off it
```

## Risks

```yaml
- risk: The two descriptions of a card drift and the list overlaps itself.
  shows: note_card_metrics_test.dart's matrix stops being exact.
  guard: Colour is a Card.color, not a row; the layout/ boundary is a grep
         in the done gate and a case in the matrix.

- risk: Card(color:) does not give the exact hex. Material blends
         surfaceTintColor in at the card's elevation, so the swatch renders
         near the value rather than at it — invisible in light, and enough
         to miss a contrast bar in dark.
  shows: A pixel test of the card's surface disagrees with the palette.
  guard: Clear surfaceTintColor on both cards, and assert the painted colour
         rather than the passed one.

- risk: The label chips paint a themed fill and read as grey blobs on a
         coloured card. M3's _ChipDefaultsM3 overrides no backgroundColor,
         so today they resolve transparent — but that is a Flutter default
         this project does not own.
  shows: Nothing, until someone looks at a coloured card with three labels.
  guard: A test that the chip does not paint an opaque fill, so a Flutter
         release that changes the default fails here rather than on screen.

- risk: The pair table drifts from the palette it describes — eleven lights
         in one list, eleven darks in another, and one of them reordered.
  shows: A swatch renders another swatch's dark.
  guard: One record per swatch carrying both. There is no second list to
         disagree with.

- risk: Applying live pushes a version per tap, so a user trying five
         colours queues five snapshots.
  shows: The outbox after a minute in the sheet.
  guard: setColour reads first and returns early when the value is
         unchanged; the debounce (ADR-0016) coalesces the rest, and this is
         no worse than typing.

- risk: The derived dark for an imported hex is unreadable — a colour that
         is already dark stays dark and the text goes with it.
  shows: Nothing on this app's own eleven, which all come from the table.
  guard: The derivation sets lightness rather than scaling it, so a dark
         source lands in the same band as a light one; the contrast case
         over derived darks is in the gate.

- risk: The editor's two bars stop agreeing. F048 and F056 spent real work
         making the app bar and the bottom strip one statement seen from two
         ends, and this gives both a new input.
  shows: The top paints a tinted step and the bottom a plain one.
  guard: Both resolve through the same barSurfaceOf off the same note
         colour, scrolledUnderElevation stays 0, and the editor screen test
         asserts the pair together rather than each alone.
