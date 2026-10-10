# Result - T060

## Commit

Committed on `test/T060-test-the-kits-dialogs-for-secrets` as
`be168c67`, parent `f7f7c30f` (main), with the lead's permission:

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
unchanged; the existing scenarios keep `kitSaved: true` and their
walks (V2).

Fixed in the file: the drawer walk now scrolls to a hit-testable entry
and checks the account screen is open, so the tap on "Account" no
longer misses in "the list on the open phase renders nothing either".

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

The other scenarios keep their walks: `git diff f7f7c30f HEAD` shows
the header comment, the new scenario, the new parameter (default false)
and its one branch in `_core()`, placed so no existing scenario reaches
it, and the drawer-walk fix. With the fix, all three drawer walks reach
the account screen; before it, the new
`expect(find.byType(AccountScreen), findsOneWidget)` fails in "the list
on the open phase renders nothing either" (reviewer's probe, round 1).

## Changes

```yaml
mobile/test/auth/no_secret_is_rendered_test.dart:
  the new scenario; refusingTheKit in _core(); the header comment;
  _scrollTheDrawerTo scrolls until the entry is hit-testable, and the
  drawer walk checks the account screen is open after its tap
```

## Tests

```yaml
fvm flutter analyze: No issues found
fvm dart format .:   249 files, 0 changed
fvm flutter test:    2194 passed, 0 failed, at be168c67 on f7f7c30f
```

Nothing ran on a phone or the emulator; the plan names no device step.

## Documentation

The file's header comment is the only list of what it walks; updated.
`mobile/doc/architecture/labels.md` names the file for the label sheet
only, and stays as it is.

## Follow-up

None.

## Noticed

- `T061` changes how `_core()` answers per-note batch commands; the
  new branch here sits beside `refusingViews`, away from those.
