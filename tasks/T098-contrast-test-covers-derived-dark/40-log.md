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
