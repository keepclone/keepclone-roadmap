# Log — T098

Branch `test/T098-contrast-test-covers-derived-dark`, cut from
`44dc3fab` (main at the time).

## Baseline (before the first edit)

```yaml
fvm flutter analyze: No issues found
fvm flutter test: 1666 passed, 0 failed
note_palette_contrast_test.dart: 2 tests (light, dark over the eleven)
grep "surfaceOf(": one line (the eleven's loop)
grep "HSLColor.fromAHSL": nothing
```

## The measured run (checklist step 3)

A throwaway test dumped every hue's ratios with the exception set
empty. `onSurface` of `AppTheme.dark` over the derived fill and over
`controlSurfaceOf(fill)`; only the rows near the limit:

```yaml
hue  derived   fill   control
50   #665500   5.674  4.901
55   #665E00   5.134  4.473   # misses
60   #666600   4.690  4.121   # misses; the fill's worst, r4's 4.69 holds
65   #5E6600   4.814  4.221   # misses
70   #556600   4.945  4.328   # misses
75   #4C6600   5.067  4.429   # misses
80   #446600   5.166  4.512   # clears, by 0.012
85   #3C6600   5.255  4.590
180  #006666   5.256  4.639   # the other dip, cyan
```

Against the paper: 60-75 as predicted to the hundredth; of the two
borderline hues, 55 misses (4.47) and 80 clears (4.51). Inside the
stop rule's allowance, so the set is `{55, 60, 65, 70, 75}`.

## The two local runs (checklist step 5), reverted

```yaml
_darkLightness 0.21:
  fill test:    red, "hue 60 at 4.36:1"
  control test: red, "hue 80 at 4.24:1" (the first hue outside the set)
_darkLightness 0.18:
  fill test:    green
  control test: red, "hue 55 at 5.13:1 clears: drop it from the known
                miss" -- the set cannot outlive the fix
```

`note_palette.dart` restored to 0.20; `git status` showed only the test
file before the gate.

## Gate

format 0 changed; analyze clean; contrast file 4 passed; suite 1668
passed (baseline 1666 + 2); diff over lib/doc/core/frontend empty.

Branch tip: `c1f51361` (one commit on `44dc3fab`, footer `Closes T098`).

## Review round 1 (on c1f51361)

Fresh reviewer, detached worktree at `c1f51361`; every mutation reverted
with `git checkout --`, tree clean at the end.

### Hand ratio, hue 60

```yaml
onSurface (AppTheme.dark, probed): '#EBE1D4'   # L = 0.76266
derived fill: '#666600'                          # L = 0.12328
control: 0.07 * EBE1D4 + 0.93 * 666600 (unquantised, Flutter's float
  Color): rgb(0.43651, 0.43376, 0.05820)         # L = 0.14718
fill:    (0.76266 + .05) / (0.12328 + .05) = 4.690   # test/result 4.69
control: (0.76266 + .05) / (0.14718 + .05) = 4.121   # test/result 4.12
```

WCAG sRGB linearisation, 0.2126/0.7152/0.0722. Both agree to the
hundredth; r4's 4.69 holds.

### Mutations

| mutation | fill test | control test | expected |
|---|---|---|---|
| set + 80 | green | red "hue 80 at 4.51:1 clears: drop it from the known miss" | red: yes |
| set - 55 | green | red "hue 55 at 4.47:1" | red: yes |
| `_darkLightness` 0.21 | red "hue 60 at 4.36:1" | red "hue 80 at 4.24:1" | both red: yes, matches result |
| `_darkLightness` 0.18 | green | red "hue 55 at 5.13:1 clears: drop it ..." | matches result |
| hue step 10 | green | **green** | see nit 1 |
| control test `continue`s over the set, at 0.18 | green | **green** | the skip shape loses the second direction; the branch is what forces the set to shrink |

### Gate (re-run)

format 0 changed (the fresh worktree's first run warns that
`flutter_lints` is unresolved before `pub get`; not a defect); analyze
no issues; contrast file 4 passed; suite +1668 all passed; `git diff
--stat 44dc3fab..c1f51361 -- mobile/lib doc mobile/doc core frontend`
empty; the diff removes no line, so the per-scheme tests are
unchanged; no task id in the file; no line over 80.

Public surface only (`hexOf`, `surfaceOf`, `controlSurfaceOf`,
`AppTheme.dark`); `package:checks`; every `because:` names hue and
ratio. The set's comment gives the reason and the measured ratios
without narrating history.

### Defects

1. **`_derivedDarks`' comment states a false premise.** "at a fixed hue
   and lightness, luminance only rises with saturation" holds near
   yellow and fails elsewhere: at hue 240, HSL L 0.2, saturation 1 is
   `#000066` (L 0.0096) and saturation 0 is `#333333` (L 0.0331) —
   luminance falls with saturation. The conclusion the test rests on
   is still true (every HSL-L-0.2 colour has channels whose max + min
   is 0.4, and the lightest of them is `#666600`, the fully saturated
   yellow the grid lands on), so the test's coverage is sound; the
   sentence giving the reason is not. Fix: say that the lightest dark
   the derivation can produce is the fully saturated yellow, which the
   grid lands on — not that saturation always raises luminance. The
   plan's decision 2 carries the same wording (store only; not the
   code's concern).

### Nits

1. The two-way check holds only for set members the grid visits. With
   the step at 10, 55/65/75 are never reached and the test stays green
   with a stale set. A one-line guard (every member of
   `_knownControlMisses` is a multiple of the step, or a
   `check(visited).containsAll(...)`) would close it; low value while
   the grid is a literal 5 two lines above.
2. Shape: the `if`/`else` is the simplest form that checks both
   directions; a table-driven `hue -> expectation` would be heavier
   for no gain. Keep it.

### Verdict

**accept after fixes**: defect 1 (reword one sentence of the
`_derivedDarks` doc comment). Nit 1 at the executor's discretion.

### Findings to file

None new beyond the result's three and the cyan dip it already names.

Accepted by the lead after rewording the _derivedDarks doc comment (the lightest dark the derivation produces is the saturated yellow at hue 60; saturation can darken a fill away from yellow), amended; the tip at accept is the sha `roady task accept` records.
