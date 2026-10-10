# Log - T060

Worked at main `d0b92e99`, under a lead. The lead's brief took over the
status commands (`roady task start`, `roady task review`) and the store
commit; this session made the commit in keepclone with the permission
the lead passed on.

## Assumptions, checked against the tree

```yaml
open-phase scenarios pass kitSaved: true or refusing: true; no
resetRecoveryKitOffer:
  held. Four PhaseRoute scenarios: three kitSaved: true, one
  refusing: true. grep for resetRecoveryKitOffer finds nothing in
  lib/ or test/.
_core() has no switch that refuses Command_RecoveryKit alone:
  held. Only refusing (everything) reaches it.
_AskFirst and _CouldNotBeMade have only const text:
  held, read in offer_recovery_kit.dart.
a refused RecoveryKit reaches _mintAndShow's catch, which shows
_CouldNotBeMade while stillOpen() holds:
  held, read; and the new scenario shows the dialog on screen.
no doc lists what this file walks beyond its header:
  held. labels.md names the file twice, both for the label sheet.
```

## The drawer walk does not reach the account screen

In "the list on the open phase renders nothing either", `_walkTheDrawer`
taps "Account" at y=600 in an 800x600 test screen; the tap misses and
flutter_test prints a hit-test warning. The test passes, but the
account screen is not opened from the drawer in that scenario. The
same warning is printed on the base `d0b92e99`, so it predates this
branch.

Not fixed here. The fix changes what an existing scenario walks, and
the plan's checklist asks that the other scenarios stay unchanged in
what they walk (V2, Boundaries). Left in `50-result.md` under
Follow-up for the lead.

## Review round 1 - reviewer, 2026-10-10

Reviewed `d82d71d5` in a separate worktree; base `d0b92e99` (merge-base
with main). The diff touches only
`mobile/test/auth/no_secret_is_rendered_test.dart`; `mobile/lib/` is
unchanged. Every probe below was reverted; the tree was left clean.

```yaml
gates:
  fvm flutter analyze: No issues found
  fvm dart format .:   249 files, 0 changed
  fvm flutter test:    +2186, All tests passed
criteria:
  both dialogs rendered inside the walk, each shown on screen:
    shown: yes. The expects on "Save your recovery kit?" and
      textContaining("could not be made") come before each walk.
  the walk fails with the refusal in "could not be made":
    shown: yes. My probe (caught error interpolated into the dialog's
      text): the new scenario fails at line 263, "Actual: 'The kit
      could not be made just now (CoreRefused(Failure.internal(message:
      correct-horse-battery-staple)))...' Reason: a Text renders it".
      The base test file under the same probe: +14, All tests passed.
  the walk fails with the poisoned text in the question:
    shown: yes. My probe: fails at line 258 (the first walk),
      "Actual: 'It is the only way back onto this account ...'".
  the header comment names both dialogs:
    shown: yes, and truthfully: the question over the open phase, and
      "could not be made" after a refused mint.
  analyze and test clean: yes, see gates.
vetoes V1-V4: the work follows each; none is contradicted.
own probe, SelectableText:
  _nothingShows with its SelectableText half removed: +15, all pass.
  Nothing in the file renders the poison as a SelectableText, so this
  is expected. The half does matter: with the refusal put into "could
  not be made" as a SelectableText, the real check fails at line 263
  ("a SelectableText renders it") and the reduced check passes.
```

### Finding 1 (minor): the drawer-walk fix belongs in this task

Confirmed: in "the list on the open phase renders nothing either" the
tap on "Account" lands at Offset(168.0, 600.0) on an 800x600 screen
and misses. Same warning on the base test file. With
`expect(find.byType(AccountScreen), findsOneWidget)` added after that
tap, only this scenario fails ("Found 0 widgets with type
AccountScreen"); the other two drawer walks reach the account screen.

Trial fix, reverted: in `_scrollTheDrawerTo`, scroll until
`find.text(entry).hitTestable()` instead of `find.text(entry)`, plus
that expect. Result: +15, all pass, no hit-test warning, all three
drawer walks reach the account screen.

Why it is inside the boundaries: V2 keeps `kitSaved: true` and the
walks as written, and `_walkTheDrawer`'s own comment says the walk
"goes on to the account". The fix makes the walk do that; it adds no
screen and no claim. It is one private helper in the one file this
task changes, no `lib/` change, no shared fake. The task's goal is
"the walk covers the screens it is meant to cover", and the project's
fold-in rule asks that a finding in code the task touches, fixable
inside its boundaries, is fixed in the task.

Asked: fold in the helper change and the expect, and say it in one
line of `50-result.md` instead of the Follow-up entry.

Exit: back, for finding 1 only. Everything else is shown.
- 2026-10-10 lead: review round 1 at d82d71d5, exit back, 1 minor (the drawer walk's tap on Account misses on the 800x600 test screen, so one existing scenario never reaches the account screen; on the base too; inside the Boundaries, the reviewer's trial fix scrolls to a hit-testable entry and asserts the screen). Folded in. No RFC. The reviewer ran the gates and three probes in its worktree.
- 2026-10-10 executor: finding 1 folded in as the reviewer's trial fix (`_scrollTheDrawerTo` scrolls to `find.text(entry).hitTestable()`; the drawer walk expects `AccountScreen` after the tap), amended into the one commit, rebased onto `f7f7c30f` without conflict. New tip `be168c67`. analyze clean, format 0 changed, test 2194 passed; the "Account" hit-test warning that was in the full report at `d82d71d5` is gone.
- 2026-10-10 reviewer, review round 2 at `be168c67`: `git diff d82d71d5 be168c67` on the test file is the hitTestable scroll and the `AccountScreen` expect, as asked; the commit against its parent `f7f7c30f` touches only the test file. `fvm flutter test`: +2194, all passed; no hit-test warning comes from this file. Finding 1 closed. Exit: accept.
- 2026-10-10 lead: review round 2 at be168c67 (rebased onto f7f7c30f, no conflict, suite run again), exit accept, 0 findings. No RFC.
