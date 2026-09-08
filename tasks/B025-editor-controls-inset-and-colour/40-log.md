# Log

## Baseline, before the first edit

```
cd frontend && fvm flutter analyze   -> No issues found!
cd frontend && fvm flutter test      -> 01:51 +1845: All tests passed!
```

Nothing was already failing, so every hit from here is this branch's.

## The plan was corrected twice, both in the same direction

**`controlSurface` is public, not private.** The plan asked for "one new
private helper" and the done gate asks
`control_chrome_contrast_test.dart` to hold the coloured control fill to
4.5:1. A private helper cannot be read from a test, and that file tests
decisions rather than renderings — every other pair in it is read off a
public `AppTheme` member, `barSurface` included. So the helper is public,
beside `barSurface` and for the same reason. The plan now says so.

**The `secondaryContainer` gate line contradicted its own instruction.**
It expects the grep to return nothing, but the plan also keeps
`_actionStyle`'s "neutral rather than `secondaryContainer`" reasoning —
which is prose *about* the role the chrome does not use. The line now
excludes doc comments; no code in `core/theme/` or `note_editor/`
reaches for the accent, which is what it was asking.

## Red before green, and where it could not be

Only one of the new claims can fail as an assertion on the code as it
stood: the app bar's ruler needs no new API, and it failed with the
archive fill at 796 against the note's own 784 — the 12 `actionsPadding`
was defaulting to zero, exactly as `10-description.md` measured it.

Everything else is reached through a `noteColour` parameter that does not
exist on the old signatures, so the red there is a compile failure rather
than a measurement. Worth knowing before the next task writes a checklist
step that expects otherwise: a change that threads a new parameter cannot
be demonstrated red-then-green at the assertion level.

## What the transparent bars cost, and did not

Nothing on screen, and the widget tests are the reason to say so rather
than assume it: `Scaffold` wraps `appBar` and `bottomNavigationBar` in a
`Material` of its own `backgroundColor`, so a transparent bar shows the
note. The test that would have missed a black band is the one checking
only that a bar paints nothing — so all three coloured cases check the
body's colour in the same breath.

The `_StripSurface` flicker the plan flagged as worth a look by hand
(`AnimatedContainer` crossing to a translucent colour while a colour is
applied or cleared) is on the by-hand list below, not covered by a test.

## The by-hand look, and how it was taken

`golden_path_check.py` builds and installs this branch, so the emulator was
already carrying it — the two short adb scripts that followed only had to
drive it. Reusing that file's `Device` helpers rather than tapping at
coordinates is what made it repeatable; the scripts are throwaway and are
not in the repository.

Measuring the screenshots beat looking at them for the ruler: the eye read
the archive pill as ending a few pixels right of the more circle, and both
in fact end on the same column. Worth remembering the next time a
one-pixel alignment claim is checked by eye.
