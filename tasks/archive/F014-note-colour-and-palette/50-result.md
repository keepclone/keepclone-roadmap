# Result

## Commit

```
feat(notes): give a note a colour, and somewhere to pick one

A note carries a hex, always its light value, and each device paints
its own brightness from it: Keep's eleven render from a light/dark
pair table and any other hex is derived, so an importer can write a
colour from a palette this app has never heard of. A value that is
not #RRGGBB renders uncoloured, throws nothing, quarantines nothing
and is handed back verbatim -- colour is decoration, and holding a
record over it would cost the user their text.

It reaches the card as a surface rather than a row, so a coloured
card and an uncoloured one measure the same and the list's height
prediction does not move. On the editor it reaches the whole screen,
and the bar surface F048 and F056 built steps off the note's colour
instead of off `surface`, so "the note runs on under here" survives
being coloured. The palette sheet F003 left empty is now Keep's
eleven plus Default, applying on tap and staying open.

Closes F014
```

## Rebased onto main, and renumbered

`F058` landed on `main` while this was in flight and minted **ADR-0032** for
itself. This branch had minted the same number, so the rebase collided in
`doc/adr/README.md` and this record became **ADR-0033**: the id on `main` is
the published one, and `00-RULES.md`'s "a record is never renumbered" governs
records in the corpus rather than one that has not landed. The file, its
`id`, its heading, its reverse-edge comment and all nine references to it
across the code and the docs moved with it.

Nothing else conflicted — `F058` touched sync's own files and the two screens
that read its status, none of which this task changes. The gate below was
re-run after the rebase, on the merged tree.

## Summary

Colour is a new field on the note row and in the note payload, stored as a
raw `#RRGGBB` string and resolved to a `Color` only at render time. That one
choice is what makes the rest fall out: nothing normalises the value on the
way in, so a value this build cannot read survives a read and a re-push
without anything having to preserve it deliberately.

The reviewer's two interesting files are `core/theme/note_palette.dart` — the
pair table, the derivation and its constant, and the bar step — and
`doc/adr/0033-note-colour-is-a-hex-rendered-per-brightness.md`, which records
what a later reader would otherwise re-derive wrongly. Two constants in the
palette were **measured rather than chosen**, and both differ from what
`30-plan.md` predicted; `40-log.md` has the numbers.

The payload generation is not bumped: the field is additive, coupled to
nothing and round-trippable, which is ADR-0026 §3 exactly.

## Changes

```yaml
frontend/lib/core/theme/note_palette.dart:   NEW. Keep's eleven as one record
    per swatch carrying both values; `surfaceOf` (four steps, in order);
    `barSurfaceOf`; `parse` and `hexOf`. The derived dark keeps hue and
    saturation at lightness 0.20.
frontend/lib/core/theme/app_theme.dart:      `barSurface` and
    `editorAppBarBackground` take an optional note colour and resolve off it;
    new `chipsWithoutAFill`, which is the only lever that reaches a `Chip`'s
    opaque fill.
frontend/lib/notes/data/notes_table.dart:    nullable `colour` column, with
    why it is a string.
frontend/lib/notes/data/note_repository.dart: `_toNote`, `snapshot` and
    `replace` carry it; new `setColour`, which is its own method because
    Default is a real value and `update`'s nullable parameters cannot say it.
frontend/lib/notes/domain/note.dart:         `String? colour`.
frontend/lib/notes/domain/note_snapshot.dart: the field, emitted only when
    set, read only when it is a string.
frontend/lib/notes/domain/note_record_handler.dart: 'colour' in
    `payloadFields`, so the column carries it rather than the unknown-field
    round trip.
frontend/lib/notes/domain/note_service.dart: `setColour`, which reads first
    and returns early when nothing changes; the conflict copy carries it.
frontend/lib/notes/domain/editor_session.dart: `setColour` delegate.
frontend/lib/notes/presentation/note_editor/widgets/note_colour_sheet.dart:
    the real palette -- Default plus eleven, ticked case-insensitively,
    applying on tap and staying open, reporting rather than popping.
frontend/lib/notes/presentation/note_editor/widgets/editor_bottom_bar.dart:
    the colour button takes the current colour and reports a choice.
frontend/lib/notes/presentation/note_editor/note_editor_screen.dart: the
    colour is resolved once and worn by the Scaffold, the app bar and the
    strip.
frontend/lib/notes/presentation/note_editor/widgets/note_label_chips.dart:
    runs on `chipsWithoutAFill`, or the editor's chips are grey blobs on a
    coloured note.
frontend/lib/notes/presentation/notes_list/widgets/note_card.dart:
    `Card(color:)` with the surface tint cleared; the label strip runs on
    `chipsWithoutAFill`.
frontend/lib/notes/presentation/trash/widgets/trashed_note_card.dart: the
    same, minus the chips it never had.
```

Documentation:

```yaml
doc/adr/0033-...md:            NEW. Eight claims, five alternatives; the two
                               maintainer calls are typed `preference`.
doc/adr/README.md:             its row.
doc/architecture/records.md:   the note payload gains a Colour section.
doc/prototype.md:              colour moves to the built list; "background
                               colors/images" narrows to images.
frontend/doc/architecture/notes-list.md:   colour is a surface and not an
    input to the prediction, plus the `Chip`/`canvasColor` trap.
frontend/doc/architecture/editor-screen.md: the palette sheet's real
    contract; the coloured-chrome rule and where the bar's alpha comes from.
frontend/doc/architecture/trash.md:        the trashed card is coloured too.
frontend/doc/architecture/scope-and-limits.md: colour is built; images are
    not.
```

## Tests

```yaml
run:
  - cd frontend && fvm dart run build_runner build --delete-conflicting-outputs
  - cd frontend && fvm dart format .
  - cd frontend && fvm flutter analyze     # no issues
  - cd frontend && fvm flutter test        # all green, 1197 tests
  - cairn arch check                       # no findings
  - cairn adr check                        # no findings
  - git diff --name-only -- frontend/lib/notes/presentation/notes_list/layout/
                                           # empty
  - grep -rn "Color(0x" frontend/lib/notes/ # nothing
```

`grep -rn "not built yet" frontend/lib/notes/presentation/note_editor/`
returns two hits, both predating this task and both about other features —
`not_yet_implemented_dialog.dart` and a doc comment listing the bar's
remaining placeholders. The string it was written to catch, "Note colours are
not built yet.", is gone.

New and extended tests:

```yaml
core/note_palette_test.dart:            NEW. Each swatch renders its own
  pair; a lower-case value still finds the table; an imported hex derives
  with its hue within 2 degrees and a lightness inside the band; null, '',
  '#FFF', '#GGGGGG', 'rgb(1 2 3)', 'FAAFA8', '#FAAFA8FF' and 'coral' all
  render nothing and throw nothing.
core/control_chrome_contrast_test.dart: `onSurface` over each of the eleven
  and over a bar on each of them, both brightnesses, at 4.5:1; the derived
  dark at every hue at full saturation; the bar's step is visible and between
  0.4x and 2x the uncoloured one.
notes/note_service_test.dart:           a colour is written and queued; set
  again to what it already is, nothing moves -- `updatedAt` included; cleared
  to Default, stored null and queued; a value this build cannot read is
  pushed back unchanged; a conflict copy carries it.
sync/payload_format_test.dart:          round trip; an absent colour emits no
  field; a non-`#RRGGBB` value round-trips verbatim; a non-string reads as
  none; the assembled note carries a colour, so the existing
  "declares every field it assembles" check now covers it.
notes/note_card_test.dart:              the card paints the swatch itself,
  not a tinted approximation; the chips paint no fill over it; an unreadable
  value leaves the card uncoloured.
notes/note_card_metrics_test.dart:      two coloured arrangements in the
  matrix, and a case asserting a coloured and an uncoloured card predict the
  same height.
notes/trash_screen_test.dart:           a trashed note keeps its colour.
notes/editor_bottom_bar_test.dart:      the button opens the palette; a tap
  reports the swatch and the sheet stays up; Default reports null; the note's
  own colour is the one ticked, however it was spelled.
notes/note_editor_screen_test.dart:     the body, the app bar and the strip
  all wear it; the bar steps off the colour rather than off `surface`; the
  app bar takes the same step once scrolled; an unreadable value leaves the
  screen bare.
```

Nothing was checked by hand or on a device. `tool/golden_path_check.py` was
deliberately not touched: it names the columns it reads and none of them
moved, and colouring a note is not on the golden path.

## Documentation

Updated: the four architecture pages above, `doc/architecture/records.md`,
`doc/prototype.md`, the ADR and its index. The `Chip`/`canvasColor` fact is a
`trap:` block on `notes-list.md` binding both chip strips and `app_theme.dart`,
so `cairn context` hands it to whoever touches either.

Deliberately left alone: `NoteCardGeometry` and everything under
`notes_list/layout/`, because a colour adds no row; `doc/security.md`, since
the server learns nothing new — the field is inside `content_json`; the
backend, for the same reason.

## Follow-up

- **`F023` opens this sheet.** `showNoteColourSheet` already takes the current
  colour and reports a choice rather than reaching for a note, which is what
  a selection over several notes needs. Nothing on the notes list calls it
  yet, deliberately.
- **`U004` translates into this field.** The import ADR now has a target: a
  Keep colour becomes one of the eleven exactly, and anything else becomes a
  hex that derives.
- **A disabled control on a coloured note in dark can miss 4.5:1.**
  `onSurfaceVariant` over Fog, Sage and Sand lands between 3.9 and 4.3.
  WCAG exempts inactive controls, and the fill goes away rather than the
  contrast, so this is not a defect — but if the disabled role is ever
  revisited, this is where it shows.
- **A derived dark is not Keep's dark.** Adding a colour to the table is what
  makes it exact; there is no mechanism that would do it on its own.
