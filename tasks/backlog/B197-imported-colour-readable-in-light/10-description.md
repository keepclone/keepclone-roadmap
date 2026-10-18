# Keep a note's text and buttons readable on an imported colour, in light and in dark

# Abstract

A note colour from outside the eleven built-in ones (an imported one)
is painted exactly as sent in light, so a dark or strong colour such as
pure blue (#0000FF) puts the note's text at about 2:1 and its buttons
lower; in dark, such colours are set to one fixed shade, and on strong
yellows the editor's round buttons then miss 4.5:1, down to 4.1:1. The
fix is one rule for both: an imported colour keeps its hue and
saturation and moves only as far as the text and buttons need to read.

# Context

Found preparing `T098` on 2026-09-27: the light case on paper (its
`30-plan.md`, decision 5 and Findings to file, 1), the dark case
measured by its run (`50-result.md`, Measured exception set). They were
filed as two tasks, this one for light and `B196` for dark; one rule now
answers both, so `B196` is merged into this task and deprecated.

Who sends such a hex: no Keep note does — Keep's palette is closed,
and an imported Keep note lands on one of the eleven (ADR-0033 r6). It
is any other importer (v3's), a future picker, or another client
writing the field, reaching a device through sync. Nothing has shipped,
so today's reach is an importer this repository does not have yet; the
rule belongs in the renderer, before an importer relies on it. The
eleven are not touched: they render from Keep's table and their own
test holds them at 4.5:1 in both brightnesses.

```yaml
code, at 90cdd41f:
  mobile/lib/notes/colour/note_palette.dart:104-112
    surfaceOf(colour, brightness): table hit first; else parse;
    `light ? parsed : _derivedDark(parsed)` - the light branch is the
    hex as sent
  mobile/lib/notes/colour/note_palette.dart:130-134
    controlSurfaceOf: onSurface at 0.07 over whatever fill it gets
  mobile/lib/notes/colour/note_palette.dart:153-171
    _derivedDark, _darkLightness 0.20
  mobile/lib/notes/editor/note_editor_screen.dart:722-725
    the editor's controls wear controlSurfaceOf(surfaceOf(colour)) for
    any colour, derived ones included
  mobile/lib/notes/list/widgets/note_card.dart:313-316, 355
    the card's fill, and the rung its picture tiles wear (B110)
  mobile/test/notes/colour/note_palette_contrast_test.dart
    _knownControlMisses {55, 60, 65, 70, 75}: dark, the button misses
the record:
  doc/adr/0033-note-colour-is-a-hex-rendered-per-brightness.md:166
    "| any other `#RRGGBB` | itself in light, derived in dark |"
  r4 (lines 33-41): 0.20, sized for text on the fill, dark only
measured on 2026-10-06 against AppTheme (onSurface light #1F1B13,
dark #EBE1D4), fully saturated sources:
  light, as sent:
    '#0000FF': text 2.00, button 1.84
    '#800080': text 1.82, button 1.71
    '#008000': text 3.34, button 3.05
    '#FF0000': text 4.29, button 3.83
  light, the lowest lightness at which the button clears:
    hue 60 (yellow): 0.285     hue 240 (blue): 0.745
  dark at 0.20, the button:
    55: 4.47  60: 4.12  65: 4.22  70: 4.33  75: 4.43  80: 4.51
    180: 4.64   # cyan, the next to fall under a fixed number
  dark, the highest lightness at which the button clears:
    hue 60: 0.185   hues 55-80: 0.19-0.20   blues: above 0.40
```

The button, not the text, is the bound in both brightnesses: its fill
is the note's colour stepped 0.07 toward `onSurface`, so it always sits
closer to the text colour than the note does. A rule sized for the
text alone is how 0.20 came to hold the fill and miss the button.

How Keep and the old client draw it. Keep draws a note's text and its
icons in one ink on every colour, the theme's text colour, and never
changes the ink per note; it can do that because its palette is
closed, pale in light and muted in dark. This rule keeps the one ink
and moves the fill instead, which is the same bargain for a colour
Keep would never send. The old client (`frontend/`, frozen) had
today's rule exactly — verbatim in light, 0.20 in dark — and tested
only the text on the derived dark.

## Decided: one rule, moving a colour only as far as it must

Decided by the maintainer on 2026-10-06, from the renderings in
`screenshots/` (light: today, 1, 2, 2b, 3; dark: today, A, C):

```yaml
a colour outside the eleven:
  keeps: its own hue and saturation
  lightness: the closest to a starting value at which onSurface
             clears 4.5:1 on controlSurfaceOf the fill
  light: starts at the colour as sent; moves up only if needed
  dark:  starts at 0.20; moves down only if needed
  always ends: at lightness 1 or 0 every colour reads, so the
               search cannot fail
defaults taken:
  dark start: 0.20 - every hue but the yellows paints as today, inside
              Keep's own dark band (0.15-0.32)
  _controlStep: 0.07 - unchanged; the eleven are tuned to it
```

In light, a colour that already reads paints exactly as sent — strong
yellow, orange, sky, a pastel — and a dark one is lifted to the nearest
shade of itself that reads. In dark, only hues 55-80 move, by at most
0.015, which the rendering shows is not visible.

Why the others were not taken:

| Considered | What it does | Why not |
|---|---|---|
| One light floor, L 0.745 (2) | Every imported colour darker than blue's need turns pastel | Changes colours that read as sent (yellow at 13.9:1 on the button) |
| One fixed light lightness, L 0.80 (2b) | Every imported colour a pastel at Keep's lightness | Changes every colour, pale ones darker; at full saturation still brighter than Keep's eleven, which are also muted, so the grid does not match Keep either |
| Text flips to white (3) | The exact colour, white text where dark fails | About 10% of colours read with neither ink (#FF0000: 3.83 dark, 3.94 white), so it needs a lift as well; every role on the note needs a second ink; holds in light only, since dark never shows the colour as sent |
| Record the cost | Unchanged | A known readability miss, shipped on purpose |
| Dark: L 0.18 for every colour (`B196`'s A) | Every imported dark a shade darker | Looks the same as C; with the light rule a search, a constant beside it is a second mechanism |
| Dark: no rung on a derived fill (`B196`'s B) | Buttons sit flat on an imported note | Loses the one rung ADR-0033 gives a coloured note |

Not decided here: what an importer writes. An importer may translate a
foreign colour into one of the eleven, or ask once per import whether
to keep, adjust or re-pick colours that read badly (ADR-0033: the
translation is the importer's problem); that is v3's importer to
decide. Either way the renderer needs this rule, because a hex reaches
a device by more paths than the importer.

Decided in preparation, open to the maintainer's veto: the defaults
in `30-plan.md`, "Open to veto". Nothing here changes what a note
stores or the eleven ADR-0033 r6 fixes; the change is what a device
paints.

Where this stops: the ink the buttons' icons are drawn in is `B198`'s,
the muted ink of checked items and faint icons is `T108`'s, and the
card's play mark is `B199`'s. This task holds the one pair those tasks
read, `onSurface` on the fill and on `controlSurfaceOf` the fill.

# Goal

A note carrying any `#RRGGBB` shows its text at 4.5:1 or better, and
`onSurface` on its buttons' fill at 4.5:1 or better, in light and in
dark, the colour moving no further than that needs; the colour test
proves it at every hue without a known-miss set.

# Acceptance Criteria

- `NotePalette.surfaceOf` paints a hex outside the eleven by the rule
  above, in both brightnesses, through one function; the eleven still
  render from the table, and nothing a note stores changes.
- `note_palette_contrast_test.dart`, over a grid of hues and source
  lightnesses (including `#0000FF` and `#800080`), checks `onSurface`
  on the fill and on `controlSurfaceOf` the fill at 4.5:1 in light and
  in dark, naming hue, lightness and ratio on failure; it has no
  `_knownControlMisses`. Seen red on today's code.
- A test shows a colour that already reads in light paints exactly as
  sent (such as `#FFFF00` and `#CDE7FF`), and a hue that reads at 0.20
  in dark paints at 0.20; a colour that moves keeps its hue and
  saturation and stops within 0.01 of the lightness at which it starts
  to read.
- ADR-0033 says what the rule makes true, revised under
  `doc/adr/00-RULES.md`: the table row for any other `#RRGGBB`, r2's
  "the stored value is the light one" read with what light now paints,
  r4's number and reason restated as the rule, and r4's evidence naming
  the test.
- `mobile/doc/architecture/editor.md`'s colour section agrees with the
  ADR.
- Frames of an imported blue note in light and an imported yellow note
  in dark, card and editor, each before and after, drawn from the real
  widgets, are in the task's `artifacts-<sha>/`.
- The mobile gate in `CLAUDE.md` is clean.

# Evidence

- `screenshots/options-light.png` and `screenshots/options-dark.png`:
  the renderings the decision was made from, drawn with the app's own
  `onSurface` values and the 0.07 step (PIL, not the widget)
- `T098`'s `30-plan.md` (decision 5, Held for the maintainer) and
  `50-result.md` (Measured exception set; Follow-up; Documentation)
- `B196`, deprecated into this task: its options and on-paper knobs
- `mobile/lib/notes/colour/note_palette.dart:104-112, 130-134, 153-171`
- `mobile/lib/notes/editor/note_editor_screen.dart:722-725`
- `frontend/lib/core/theme/note_palette.dart:106-113, 175-178` and
  `frontend/test/core/control_chrome_contrast_test.dart:179`: the old
  client's rule and its one derived-dark check
- `doc/adr/0033-note-colour-is-a-hex-rendered-per-brightness.md:33-41, 166`
