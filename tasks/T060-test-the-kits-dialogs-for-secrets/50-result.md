# Result - T060

## Commit

Committed on `test/T060-test-the-kits-dialogs-for-secrets` as
`d82d71d5`, parent `d0b92e99` (main), with the lead's permission:

```text
test(auth): walk the recovery kit's two dialogs for secrets

The no-secret walk never built the kit question or "could not be
made": every open-phase scenario had the kit saved or the settings
read refused. A later change that put an error's text into either
dialog would have passed. A new scenario opens the phase with the kit
unsaved and only the mint refused, and walks both dialogs.

Closes T060
```

Steps the lead's brief took over from the skill: `roady task start`
and `roady task review` (not run), the store commit (not made), and the
keepclone commit (made here, with the lead's permission).

## Summary

`mobile/test/auth/no_secret_is_rendered_test.dart` gains one scenario,
"the kit offer renders nothing, asked and then refused", through
`PhaseRoute` as the app draws the open phase (V1). The settings answer
with the kit unsaved, so the question is asked; "Show the kit" is
tapped; the mint alone is refused with the poisoned text, so "could not
be made" is shown; it is closed and the list is walked once more.
Before each walk, a check shows the dialog under walk is on screen.
`_core()` gains `refusingTheKit`, which refuses `Command_RecoveryKit`
alone. The header comment names both dialogs. `mobile/lib/` is
unchanged; the existing scenarios are unchanged (V2).

## Acceptance Criteria

```yaml
a scenario opens the phase with the kit unsaved and a settings read that
answers; both dialogs are walked, each shown on screen when checked:
  pass. The scenario expects "Save your recovery kit?" before the first
  walk and textContaining("could not be made") before the second.
  Probe: the same scenario with kitSaved: true fails at the first
  expect ("Found 0 widgets with text 'Save your recovery kit?'"), so
  the on-screen check can fail.
the walk fails if the refused mint's text is put into "could not be
made":
  pass. Probe M1 (lib, reverted): _CouldNotBeMade takes the caught
  error and writes it into its sentence. The new scenario fails at the
  second walk: "Actual: 'The kit could not be made just now
  (CoreRefused(Failure.internal(message:
  correct-horse-battery-staple))). ...' Reason: a Text renders it".
the walk fails if the poisoned text is put into the question:
  pass. Probe M2 (lib, reverted): _poison appended to _AskFirst's
  sentence. The new scenario fails at the first walk ("Showing it makes
  a fresh key for this account. correct-horse-battery-staple ... a
  Text renders it"). The base test file under the same probe passes
  all 14 tests, so the gap was real.
the header comment names both dialogs:
  pass. "the recovery kit's question over the open phase, and its
  \"could not be made\" after a refused mint" (git diff d0b92e99).
fvm flutter analyze and fvm flutter test are clean:
  pass. See Tests.
```

The other scenarios are unchanged in what they walk: `git diff
d0b92e99 HEAD` shows only the header comment, the new scenario, the new
parameter (default false) and its one branch in `_core()`, placed so no
existing scenario reaches it.

## Changes

```yaml
mobile/test/auth/no_secret_is_rendered_test.dart:
  the new scenario; refusingTheKit in _core(); the header comment
```

## Tests

```yaml
fvm flutter analyze: No issues found
fvm dart format .:   249 files, 0 changed
fvm flutter test test/auth/no_secret_is_rendered_test.dart: 15 passed
fvm flutter test:    2186 passed, 0 failed
```

Nothing ran on a phone or the emulator; the plan names no device step.

## Documentation

The file's header comment is the only list of what it walks; updated.
`mobile/doc/architecture/labels.md` names the file for the label sheet
only, and stays as it is.

## Follow-up

- In "the list on the open phase renders nothing either", the drawer
  walk's tap on "Account" lands at y=600 on an 800x600 test screen and
  misses (flutter_test prints a hit-test warning; the test passes). The
  account screen is not opened from the drawer in that scenario. Same
  on the base `d0b92e99`. Not fixed: it changes what an existing
  scenario walks, which the plan's V2 and checklist keep unchanged.
  The account screen itself is walked by its own scenarios. A test
  task for the lead to place.

## Noticed

- `T061` changes how `_core()` answers per-note batch commands; the
  new branch here sits beside `refusingViews`, away from those.
