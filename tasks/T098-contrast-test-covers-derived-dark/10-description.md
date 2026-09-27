# Check the derived dark's contrast in the mobile colour test

# Abstract

`ADR-0033` r4 derives the dark of any hex outside the eleven swatches
at lightness 0.20, because that is the largest value at which
`onSurface` clears 4.5:1 over every hue in the dark scheme (4.69:1;
the worst hue is 60). The old client's contrast test checked that
claim at every hue. Mobile's contrast test checks the eleven swatches
only, so a change to the derivation or to the dark scheme's
`onSurface` fails nothing.

The same test has to hold the editor's controls over a derived fill,
which neither client ever checked: the editor paints every pill and
circle on a coloured note with `controlSurfaceOf(fill)`, derived fills
included, and on paper `onSurface` on that control misses 4.5:1 for
yellow hues (about 4.1:1 at hue 60). Which colour moves is the
maintainer's call from a picture (`30-plan.md`, Held for the
maintainer); until then the test carries those hues as a named
exception.

# Context

Found in `F117`'s execution (its `50-result.md`, Findings to file, 3).
A test gap, not a behaviour gap, for the fill: the shipped derivation
is the old client's (`_derivedDark`, `_darkLightness = 0.20`), so v2.1.
The control pair is a behaviour gap the new test is the first to see.

```yaml
mobile, at 44dc3fab:
  mobile/test/notes/colour/note_palette_contrast_test.dart:15-39
    one test per scheme: onSurface on controlSurfaceOf(fill) for every
    NotePalette.swatches entry clears 4.5:1; no hex outside the table
  mobile/lib/notes/colour/note_palette.dart:104-112 surfaceOf: a hex
    outside the table paints _derivedDark in dark
  mobile/lib/notes/colour/note_palette.dart:130-134 controlSurfaceOf:
    onSurface at alpha 0.07 over the note's fill
  mobile/lib/notes/colour/note_palette.dart:153-171 _derivedDark,
    _darkLightness = 0.20, and the comment carrying r4's numbers
  mobile/lib/notes/editor/note_editor_screen.dart:537-540
    the editor's controls wear controlSurfaceOf(surfaceOf(colour)) for
    any colour, derived ones included
the old client's test (read-only reference):
  frontend/test/core/control_chrome_contrast_test.dart:169-186
    'and so is any colour an importer sends, at every hue': hue 0..355
    step 5, HSL(hue, 1, 0.5) -> hexOf -> surfaceOf(dark); onSurface
    over it >= 4.5. The control over a derived fill: not checked
the record:
  doc/adr/0033-note-colour-is-a-hex-rendered-per-brightness.md:33-41
    r4, evidence the source comment in note_palette.dart
```

# Goal

Mobile's colour test fails if a derived dark stops clearing 4.5:1 for
`onSurface` at any hue, as ADR-0033 r4 claims, and states in code at
which hues the control over a derived dark does not.

# Acceptance Criteria

- `note_palette_contrast_test.dart` gains a test over every hue (5
  degrees apart, 0 to 355, fully saturated at HSL lightness 0.5) that
  derives the dark through `NotePalette.surfaceOf` from the hex
  `NotePalette.hexOf` writes, and checks `onSurface` of
  `AppTheme.dark` over it at 4.5:1 or better, naming the hue and the
  ratio on failure.
- A second test checks `onSurface` over
  `controlSurfaceOf(derived fill)` at the same hues. Every hue outside
  one named exception set clears 4.5:1; every hue inside it is
  asserted still to miss, so the set cannot outlive a fix. The set's
  comment gives the reason and the ratios measured; the result lists
  them.
- Both tests are seen red by raising `_darkLightness` past 0.205
  locally (not committed); the result says so.
- Whether r4's evidence should point at the new test instead of the
  source comment is named in the result for the lead (a record edit is
  not this task's).
- The mobile gate in `CLAUDE.md` is clean.

# Evidence

- `F117`'s `50-result.md`, Findings to file, 3
- `mobile/test/notes/colour/note_palette_contrast_test.dart:15-39`
- `mobile/lib/notes/colour/note_palette.dart:104-112, 130-134, 153-171`
- `mobile/lib/notes/editor/note_editor_screen.dart:537-540`
- `frontend/test/core/control_chrome_contrast_test.dart:169-186`
- `doc/adr/0033-note-colour-is-a-hex-rendered-per-brightness.md:33-41` (r4)
- `30-plan.md`, Held for the maintainer: the on-paper ratios
