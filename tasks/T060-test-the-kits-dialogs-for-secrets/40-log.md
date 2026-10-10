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
