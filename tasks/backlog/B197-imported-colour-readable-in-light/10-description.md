# Keep a note's text readable on an imported colour in light, as in dark

# Abstract

In light mode a note colour from outside the eleven built-in ones is
painted exactly as sent, so a dark or strong colour such as pure blue
(#0000FF) puts the note's dark text at about 2:1 contrast, on the card
and in the editor; in dark mode such colours are already adjusted to
stay readable. No Keep import sends such a colour, but another importer
or a future colour picker could. Every fix changes ADR-0033's rule for
light mode, so the maintainer chooses first.

# Context

Found preparing `T098` (its `30-plan.md`, decision 5 and Findings to
file, 1), on 2026-09-27; T098 deliberately tests derived hexes in
dark only, because no rule holds them in light.

```yaml
code, at 44dc3fab:
  mobile/lib/notes/colour/note_palette.dart:104-112
    surfaceOf: table hit first; else parse; `light ? parsed :
    _derivedDark(parsed)` - the light branch is the hex as sent
  mobile/lib/notes/colour/note_palette.dart:130-134
    controlSurfaceOf: onSurface at 0.07 over whatever fill it gets
the record:
  doc/adr/0033-note-colour-is-a-hex-rendered-per-brightness.md:166
    "| any other `#RRGGBB` | itself in light, derived in dark |"
  r4 (lines 33-41): the bound, dark only
on paper:
  light onSurface over #0000FF: about 2:1
```

Who sends such a hex: no Keep note does — Keep's palette is closed,
and an imported Keep note lands on one of the eleven (r6). It is any
other importer (v3's), a future picker, or another client writing the
field. Nothing has shipped, so today's reach is the importer this
repository does not have yet; the bound belongs with the rule, before
an importer relies on it.

## Why this is a reading of ADR-0033, not a code fix

The table says "itself in light". Any fix makes that row say something
else, so the maintainer reads the options before code changes:

| | What the person sees on an imported dark blue note in light | For | Against |
|---|---|---|---|
| Derive in light too | The note shows a lighter blue, as light as it needs to be for dark text | Mirrors r4: one rule, "a colour outside the eleven is derived at a lightness where the text reads" | The light value is no longer the one the record carries; a pale colour stays as sent, a dark one is lifted — the stored hex and the painted one differ in light, which r2 ("the stored value is the light one") now has to qualify |
| Light text over a dark fill | The note keeps its exact blue, with white text | The colour is exactly what was sent | A note whose text flips colour by fill is a new rendering rule, reaching every role on the note (controls, quiet glyphs, chips); nothing in the app does it today |
| Record the cost | Unchanged: dark text on a dark imported colour | No work | A known readability miss in the shipped rule, owned in ADR-0033 |

## Open questions

- Which of the three (or another), and whether the bound is 4.5:1 for
  `onSurface` on the fill alone or also the control rung (`B196`'s
  lesson: a lightness sized for the fill need not hold the control).

# Goal

A note carrying any `#RRGGBB` shows its text at 4.5:1 or better in
light as well as in dark, or ADR-0033 records why it does not; the
colour test holds whatever the rule becomes.

# Acceptance Criteria

- ADR-0033's table and rationale say what a hex outside the eleven
  renders as in light, revised under `doc/adr/00-RULES.md` with the
  maintainer's word.
- `note_palette_contrast_test.dart` checks the light case over the
  same hue grid T098 uses (and a dark, low-lightness source such as
  `#0000FF`), naming hue and ratio on failure; seen red on today's
  code unless the chosen option is to record the cost.
- `mobile/doc/architecture/editor.md`'s colour section agrees.
- The mobile gate in `CLAUDE.md` is clean.

# Evidence

- `T098`'s `30-plan.md`, decision 5 and Findings to file, 1;
  `50-result.md`, Follow-up, 1
- `mobile/lib/notes/colour/note_palette.dart:104-112`
- `doc/adr/0033-note-colour-is-a-hex-rendered-per-brightness.md:33-41, 166`
