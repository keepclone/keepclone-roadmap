- 2026-10-18 lead: prepared under a lead; ready, no signal. The ADR-0033 revision (V8) writes down the rule the maintainer decided on 2026-10-06 from renderings (10-description.md, "Decided"); drafted in the task, named for the maintainer at the accept. T108 now depends on B197, as the preparer recommended. Executor in its own worktree from 90cdd41f.

## Execution (branch `fix/B197-readable-text-on-an-imported-colour`, tip `f345b96d`)

Run under the lead's brief: no roady status command (start and review
are the lead's), commit on the task branch, store commit limited to
this directory.

### The plan's assumptions, checked at 90cdd41f

```yaml
surfaceOf callers:   held - 4 lib sites (card, editor, colour sheet,
                     palette itself) and 3 test files, as listed
_derivedDark, _darkLightness: held - read only in note_palette.dart
no test pins an imported colour in light: held - every hex literal
                     under mobile/test is one of the eleven
_knownControlMisses: held - only in note_palette_contrast_test.dart
docs naming what an imported colour paints: held - ADR-0033 and
                     editor.md:1450 only
ADR-0033 revised/Revisions: held - neither present; `cairn adr
                     rests-on ADR-0033#r4` -> nothing by edge or prose
```

### Seen red on today's rule

The new tests call `surfaceOf(hex, ColorScheme)`, which the base does
not have. So the red run was the signature change alone, with today's
rule inside it (as sent in light, 0.20 in dark): 4 of 13 failed - light
text (#330000 at 1.07:1, ...), light control, dark control (hue 55 at
4.47, hue 60 at 4.12, hue 65 at 4.22, hue 70 at 4.33), and "blue is
lifted". The two "a moved colour stops within 0.01" tests pass on
today's rule because nothing moves there; mutations 4, 6, 7 and 8 in
`50-result.md` are what show they can fail.

### Dead end: the HSL round trip

The plan's Risks say a trip through `HSLColor` and back can move a
channel by one. On this SDK it does not: a throwaway scan of every
4099th RGB value found none that changes. So a mutation that sends the
light start through the round trip is equivalent here and the as-sent
test cannot see it; the code still returns the parsed `Color` itself,
and its doc does not claim the round trip moves a channel. The as-sent
test does catch a start that moves (mutation 7).

### Frames

Drawn by a throwaway widget test (never committed, deleted after the
run) over the real `NoteCard` and `NoteEditorScreen`, `AppTheme.light`
/ `AppTheme.dark`, Roboto and Material Icons from the pinned SDK. The
"before" set was drawn at 90cdd41f before any edit, the "after" set at
`f345b96d`; the same test then put each pair side by side with the
fill and both ratios written above it (`*-compare.png`). No device
frame: owed to the next device batch (V7).

What they show beyond the numbers, for the maintainer:
- `#800080` keeps saturation 1.0, so it is lifted to a vivid magenta
  (`#F600F6`), not a muted purple. That is what the decided rule does
  at full saturation.
- On the lifted blue, the editor's "A" (formatting) icon is drawn in a
  fainter ink than the pills' icons. That ink is `B198`'s and `T108`'s,
  outside this task (Boundaries, "No ink changes").

### Gate at `f345b96d`

```yaml
fvm dart format .:   267 files, 0 changed
fvm flutter analyze: No issues found
fvm flutter test:    +2381, All tests passed (base 90cdd41f: +2372)
contrast test alone: +13, All tests passed
cairn arch check:    no findings
cairn adr check:     no findings
boundaries:          git diff --stat 90cdd41f -- core frontend
                     mobile/packages -> empty; note_palette.dart and
                     note_colour_sheet.dart import only flutter and
                     each other
```

## Review round 1 (tip `f345b96d`, base `90cdd41f`)

Exit: **accept**. No finding.

```yaml
criteria:
  1 one function, eleven from table, nothing stored: shown - surfaceOf
      -> table, parse, _readable; diff touches no parse, hexOf, write
      path, core, frontend, pubspec or packages
  2 grid test, no known-miss set, red on today: shown - 13/13 green;
      mutation 2 (dark unsearched, today's dark) red at hues 55-75
  3 as sent / at 0.20 / within 0.01: shown - mutations 4, 6, 8 red
  4 ADR-0033: shown - r4 preference owner user states the decided rule;
      r9 empirical, evidence the test, numbers re-measured below; seven
      alternatives; r1-r3, r5-r8 claim text unchanged; README row needs
      no change (title and status unchanged); cairn adr check clean
  5 editor.md: shown - signature and one sentence agree with the code
  6 frames: shown - each *-compare.png shows the fill and ratios the
      result claims; text and pills read on the right-hand frame
  7 gate: shown - analyze clean; fvm flutter test +2381 all passed;
      cairn arch check and adr check: no findings
```

The search, re-derived from `note_palette.dart`: light starts at the
parsed colour and returns it untouched if it reads; dark starts at HSL
lightness 0.20. Otherwise it bisects toward 1 (light) or 0 (dark) to
0.001 and returns the reading end, checked as an 8-bit colour, so it
cannot return a fill that misses and it ends in about ten steps. At a
fixed hue and saturation every channel is monotone in lightness, and no
fill darker than the light ink can reach 4.5:1, so "reads" flips once.

Probes (own throwaway test, deleted; outputs in the reviewer's
scratchpad, `B197-probe.txt`, `B197-m*.txt`):

```yaml
HSL round trip, all 16,777,216 colours: 0 change - executor's claim holds
every 7th 8-bit colour, both schemes:   0 misses; lowest control 4.500,
                                        lowest text 4.99 light / 5.15 dark
dark, largest move below 0.20:          0.0137 (#070700); at 1 degree,
                                        full saturation, hues 56-78 move
#800080 in light:                       #F600F6, hue 300 and saturation
                                        1.0 kept, lightness 0.25 -> 0.48
mutations on the contrast test:
  2 dark unsearched:          red, dark control
  4 precision 0.05:           red, both "within 0.01"
  5 bound by text on fill:    red, both control tests
  6 no early return (dark):   red, dark "within 0.01"
  8 dark start 0.18:          red, "paints at 0.20", dark "within 0.01"
  own, moved colour keeps 90% saturation: red, light "keeps its hue and
      saturation" (#FF0000: saturation off by 0.097)
```

The magenta: `#800080` -> `#F600F6` follows from the decided rule
(hue and saturation kept, lightness only moves), not from a defect. It
is the maintainer's to see at the accept; the result names it.

Noticed (no finding):
- `note_palette.dart:195`, "Readability only grows from [misses]
  toward [reads]": true of whether it reads, not of the ratio; for
  `#000000` in light the ratio falls from about 1.23 to 1 before it
  rises. The search is right either way.
- 2026-10-18 lead: review round 1 at f345b96d, exit accept, 0 findings, reviewer ran its own probes (the HSL round trip over every colour too). Rebased without conflict onto b0155835: tip a5250431; fvm dart format (0 changed), fvm flutter analyze (clean), fvm flutter test (2381 passed) rerun by the lead. The frames stay under artifacts-f345b96d/ (drawn at the pre-rebase tip, same change).
