# Result — T098

## Commit

```text
test(mobile): hold an imported colour's dark to 4.5:1 at every hue

ADR-0033 derives the dark of a colour outside the eleven at lightness
0.20 because onSurface clears 4.5:1 there over every hue, and the old
client's test held that; mobile checked the eleven only, so a move of
the derivation or the dark scheme failed nothing.

The control over a derived dark was never checked, and misses at
yellow hues 55-75 (4.12:1 at 60). Those hues are a named known miss
checked both ways: outside it every hue clears, inside it every hue
must still miss, so the set goes with whatever fix is chosen.

Closes T098
```

## Summary

`note_palette_contrast_test.dart` gains two dark-only tests over every
fully saturated hue, 5 degrees apart, reached as an importer reaches
it (`hexOf` → `surfaceOf(hex, dark)`):

- `onSurface` over the derived fill clears 4.5:1 (ADR-0033 r4). Green:
  worst hue 60 at 4.69:1, as r4 says.
- `onSurface` over `controlSurfaceOf(derived fill)` clears 4.5:1
  outside `_knownControlMisses`, and misses inside it. A failure names
  the hue and the ratio; a hue in the set that starts clearing says to
  drop it.

The colour fix (plan's A-D) stays held for the maintainer.

## Measured exception set

```yaml
_knownControlMisses: {55, 60, 65, 70, 75}
control ratios, dark:
  55: 4.47   # borderline on paper; misses
  60: 4.12
  65: 4.22
  70: 4.33
  75: 4.43
  80: 4.51   # borderline on paper; clears, and is outside the set
fill ratio worst: hue 60, 4.69
```

## Changes

```yaml
mobile/test/notes/colour/note_palette_contrast_test.dart:
  _derivedDarks (hue, fill) helper; _knownControlMisses with the
  reason and ratios; two tests; the file comment names both claims
```

## Tests

```yaml
seen red locally, then reverted (nothing under lib/ changed):
  _darkLightness 0.21: fill test "hue 60 at 4.36:1";
                       control test "hue 80 at 4.24:1"
  _darkLightness 0.18: fill test green; control test "hue 55 at 5.13:1
                       clears: drop it from the known miss"
done gate:
  fvm dart format .: 0 changed
  fvm flutter analyze: No issues found
  contrast file: 4 passed (the two per-scheme tests and the two new)
  fvm flutter test: 1668 passed (baseline 1666, plus the two new)
  git diff --stat 44dc3fab -- mobile/lib doc mobile/doc core frontend:
    empty
  grep "surfaceOf(": line 27 (derived) beside line 63 (the eleven)
  grep "HSLColor.fromAHSL": one line
```

## Documentation

Nothing changed: `doc/` and `mobile/doc/` state the eleven, which stays
true. For the lead, not edited here: ADR-0033 r4's `evidence` points at
`note_palette.dart`'s comment; `note_palette_contrast_test.dart` now
checks the claim at every hue and would be the stronger evidence (a
record edit under `doc/adr/00-RULES.md`).

## Follow-up

- The held colour fork (plan's A-D, A recommended): the task that picks
  it removes `_knownControlMisses` in the same change.
- Findings to file, carried from the plan and unchanged by the run:
  1. A derived hex paints verbatim in light and nothing bounds it
     (`#0000FF` puts `onSurface` near 2:1); r4 covers dark only.
  2. `onSurfaceVariant` over a coloured note (checked items, quiet
     glyphs) is held to no ratio.
  3. `B110` puts picture tiles on `controlSurfaceOf`; over a derived
     yellow it inherits this known miss.
- New from the run: cyan (hue 180) is a second, shallower dip, 4.64:1
  on the control; not a miss today, but the next nearest after 80
  (4.51) and 85 (4.59) if the dark scheme's `onSurface` moves.
