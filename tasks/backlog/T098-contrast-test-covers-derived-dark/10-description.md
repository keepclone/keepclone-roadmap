# Check the derived dark's contrast in the mobile colour test

# Abstract

`ADR-0033` r4 derives the dark of any hex outside the eleven swatches
at lightness 0.20, because that is the largest value at which
`onSurface` clears 4.5:1 over every hue in the dark scheme (4.69:1;
the worst hue is 60). The old client's contrast test checked that
claim at every hue. Mobile's contrast test checks the eleven swatches
only, so a change to the derivation or to the dark scheme's
`onSurface` fails nothing.

# Context

Found in `F117`'s execution (its `50-result.md`, Findings to file, 3).
A test gap, not a behaviour gap: the shipped derivation is the old
client's (`_derivedDark`, `_darkLightness = 0.20`), so v2.1.

```yaml
mobile, at 0607bb0f:
  mobile/test/notes/colour/note_palette_contrast_test.dart:15-39
    one test per scheme: onSurface on controlSurfaceOf(fill) for every
    NotePalette.swatches entry clears 4.5:1; no hex outside the table
  mobile/lib/notes/colour/note_palette.dart:103-112 surfaceOf: a hex
    outside the table paints _derivedDark in dark
  mobile/lib/notes/colour/note_palette.dart:153-171 _derivedDark,
    _darkLightness = 0.20, and the comment carrying r4's numbers
the old client's test (read-only reference):
  frontend/test/core/control_chrome_contrast_test.dart:169-186
    'and so is any colour an importer sends, at every hue': hue 0..355
    step 5, HSL(hue, 1, 0.5) -> hexOf -> surfaceOf(dark); onSurface
    over it >= 4.5
the record:
  doc/adr/0033-note-colour-is-a-hex-rendered-per-brightness.md:33-40 r4, evidence the old test at 0607bb0f; on
  F117's branch (845a04b4) the evidence points at the source comment
```

# Goal

Mobile's colour test fails if a derived dark stops clearing 4.5:1 for
`onSurface` at any hue, as ADR-0033 r4 claims.

# Acceptance Criteria

- `note_palette_contrast_test.dart` gains a test over every hue (at
  most 5 degrees apart, fully saturated) that derives the dark through
  `NotePalette.surfaceOf` and checks `onSurface` over it at 4.5:1 or
  better, naming the hue on failure.
- The same holds for the control over a derived fill
  (`controlSurfaceOf`), if the executor finds it not implied by the
  first; the result says which.
- The test is seen red by raising `_darkLightness` past 0.205 locally
  (not committed).
- Whether r4's evidence should point at the new test instead of the
  source comment is named in the result for the lead (a record edit is
  not this task's).
- The mobile gate in `CLAUDE.md` is clean.

# Evidence

- `F117`'s `50-result.md`, Findings to file, 3
- `mobile/test/notes/colour/note_palette_contrast_test.dart:15-39`
- `mobile/lib/notes/colour/note_palette.dart:103-112, 153-171`
- `frontend/test/core/control_chrome_contrast_test.dart:169-186`
- `doc/adr/0033-note-colour-is-a-hex-rendered-per-brightness.md:33-40` (r4)
