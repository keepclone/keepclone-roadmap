# Make the editor's buttons readable on an imported yellow note in dark mode

**Deprecated, 2026-10-06: merged into `B197`.** The maintainer chose
one rule for a colour outside the eleven in both brightnesses: it keeps
its hue and saturation and moves only as far as `onSurface` on the
control needs to clear 4.5:1 — from the colour as sent in light, from
0.20 down in dark. That is option C below, built as the same function
as `B197`'s light case, so one change, one test and one ADR-0033
revision carry both. The rendering this task asked for is
`B197`'s `screenshots/options-dark.png`. The text below stays as the
record of the options as they stood.

# Abstract

In dark mode, a note colour from outside the eleven built-in ones (an
imported one) is darkened by a fixed rule, and on strong yellows and
ambers the editor's round buttons then show their icons below the 4.5:1
contrast the app holds text to, down to 4.1:1. Every fix but accepting
the shortfall changes ADR-0033's colour rule, so it waits for the
maintainer to choose from a rendering; the recommended one darkens every
imported colour a little more in dark (lightness 0.18 instead of 0.20).

# Context

Found preparing `T098` (its `30-plan.md`, Held for the maintainer) and
measured by its run (`50-result.md`, Measured exception set), on
2026-09-27. `T098` lands the test with the missing hues as a named
two-way set, `_knownControlMisses`: hues outside it must clear, hues
inside it must still miss, so the set turns red the moment a fix makes
one of them clear. This task removes the set in the same change that
moves the colour.

```yaml
measured by T098's run (dark, fully saturated, 5 degrees apart):
  onSurface over the derived fill:   worst hue 60, 4.69:1   # r4 holds
  onSurface over controlSurfaceOf(derived fill):
    55: 4.47
    60: 4.12
    65: 4.22
    70: 4.33
    75: 4.43
    80: 4.51   # clears, by a hundredth
    85: 4.59
    180: 4.64  # cyan: a second, shallower dip; the next to fall if
               # the dark scheme's onSurface moves
the knobs, worst control over all hues (on paper, T098's plan):
  _darkLightness 0.19: 4.39-4.43           # still misses
  _darkLightness 0.18: 4.72-4.75           # clears; text on the fill ~5.3
                                           # (T098's run: hue 55 at 5.13)
  _controlStep 0.035 at 0.20: 4.39-4.42    # a halved rung still misses
  _controlStep 0 at 0.20: 4.68             # clears only by having no rung
code, at 44dc3fab:
  mobile/lib/notes/colour/note_palette.dart:104-112  surfaceOf
  mobile/lib/notes/colour/note_palette.dart:130-134  controlSurfaceOf
  mobile/lib/notes/colour/note_palette.dart:153-171  _derivedDark,
                                                     _darkLightness 0.20
  mobile/lib/notes/editor/note_editor_screen.dart:537-540
    the editor's controls wear controlSurfaceOf(surfaceOf(colour)) for
    any colour, derived ones included
  mobile/test/notes/colour/note_palette_contrast_test.dart
    _knownControlMisses {55, 60, 65, 70, 75}, after T098 lands
```

The eleven swatches are unaffected; only a hex an importer (or a
future picker) sends lands here.

## The options, from the person's side

What an imported saturated yellow note looks like in dark, with the
editor open:

| | What the person sees | For | Against |
|---|---|---|---|
| **A** (recommended) | Every imported colour's dark is a shade darker (lightness 0.18, not 0.20); the controls read clearly on all of them | One number; the controls clear 4.5:1 at every hue with margin, and text on the fill rises to ~5.3:1; 0.18 is still inside the band Keep's own darks occupy (0.15-0.32) | Every imported colour is darker, not only the yellows; r4's number and its "largest value" reason change (an ADR-0033 r4 revision) |
| B | The note's colour is exactly today's; on it, the pills and circles have no fill of their own and sit flat on the note | Imported colours look exactly as r4 renders them | The controls vanish into an imported note; the "one rung" ADR-0033 leaves a coloured note is lost there, and the editor looks different on an imported note than on a swatch |
| C | Blues, reds and greens keep today's shade; only yellows and ambers go darker | Each hue keeps as much of its colour as the ratio allows | A per-hue curve where one constant was, which someone has to understand to change; the code this repository prefers not to own |
| D | Nothing changes; the controls on an imported yellow stay at ~4.1:1 | No work, no look changes | A known miss of the 4.5:1 `mobile/CLAUDE.md` holds, shipped on purpose and recorded as a cost in ADR-0033; the test's known-miss set becomes permanent |

**Recommendation: A.** One constant, the control clears everywhere
with margin, and the shade stays inside Keep's band. Whether a
darker imported colour still reads as that colour is exactly what a
rendering shows and a ratio does not, hence the first step.

## First step, before any choice

Render the fully saturated hues (at least 45-90 and 180, and a
spread around the wheel) at lightness **0.20 and 0.18** in dark, with
a control (a pill with its icon, as the editor draws it) over each,
into `screenshots/` for the maintainer. A drawing of the rule is
enough to choose from; device frames of the chosen option come with
the change.

## Folded in

- **r4's evidence could point at the test.** ADR-0033 r4's `evidence`
  names the source comment in `note_palette.dart`; after `T098`,
  `note_palette_contrast_test.dart` checks the claim at every hue and
  would be the stronger evidence (T098's result, Documentation). The
  r4 revision this task makes (A, C, or D's recorded cost) is the
  natural place to repoint it; under B, r4 is not revised and the
  repointing is a record edit of its own under `doc/adr/00-RULES.md`.
- **Cyan is the next to fall.** Hue 180 sits at 4.64:1 on the
  control, after 80 (4.51) and 85 (4.59): under A it clears with
  margin; under B-D, a move of the dark scheme's `onSurface` can push
  it under, and the test would say so.

## Open questions

- Which option (A-D), from the rendering. Maintainer's word.
- Under A, whether r4's reason ("the largest value at which onSurface
  clears 4.5:1") is restated as a claim about the control's rung, and
  whether the dark control step `_controlStep` stays 0.07.

# Goal

On a note carrying any imported colour, in dark, the editor's
controls clear 4.5:1 for `onSurface` at every hue — or, if the
maintainer picks D, the miss is a recorded cost in ADR-0033 — and the
colour test holds that without a known-miss set.

# Acceptance Criteria

- The rendering (0.20 against 0.18 in dark, a control over each hue)
  is in `screenshots/` and the maintainer's pick is recorded in the
  task before any code changes.
- Under A, B or C: `note_palette_contrast_test.dart` has no
  `_knownControlMisses`, and every hue on T098's grid clears 4.5:1
  for `onSurface` over the control the editor draws on a derived
  fill; r4's fill test still passes.
- ADR-0033 r4 says what the chosen option makes true (its number, its
  reason, or the recorded cost under D), revised under
  `doc/adr/00-RULES.md`, and its evidence names the test.
- `mobile/doc/architecture/editor.md`'s colour section agrees with
  the ADR.
- Device frames of an imported yellow note in dark, before and after,
  are in `screenshots/`.
- The mobile gate in `CLAUDE.md` is clean.

# Evidence

- `T098`'s `30-plan.md`, Held for the maintainer: the options and the
  on-paper knobs
- `T098`'s `50-result.md`: Measured exception set; Follow-up (cyan at
  hue 180); Documentation (r4's evidence)
- `mobile/lib/notes/colour/note_palette.dart:104-112, 130-134, 153-171`
- `mobile/lib/notes/editor/note_editor_screen.dart:537-540`
- `doc/adr/0033-note-colour-is-a-hex-rendered-per-brightness.md:33-41` (r4)
