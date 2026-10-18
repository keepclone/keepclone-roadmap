- 2026-10-18 lead: prepared under a lead; ready, no signal. Executor in its own worktree from b7895fdc.

## Execution, 2026-10-18

Branch `test/T111-list-says-a-screen-could-not-open`, cut from
b7895fdc; tip `dc816532`. The lead took over the status steps (`roady task start`,
`roady task review`) and the commit; no roady status command was run.

Assumptions under "Definition of done", checked at b7895fdc:

```yaml
sentence once in mobile/, at notes_list_screen.dart:345, in no test:
  held. grep finds it at 345 and nowhere under mobile/test; the
  account and settings sentences (811, 817) are the only near matches
list reaches the navigator only through Navigator.of(context):
  held. One call, notes_list_screen.dart:333, inside
  _pushAndDrainOnReturn
Navigator and NavigatorState can be subclassed; the first route is
built without push:
  held. Flutter 3.41.9 (mobile/.fvmrc): push at navigator.dart:5011
  is an ordinary method; the first route comes from onGenerateRoute
  through the initial-routes path. The test's subclass draws the list
MaterialApp's messenger above both navigators:
  held. The snack bar shows under the nested navigator
_Keep.changedElsewhere() raises a ViewChanged the list redraws on:
  held. The "leaves the view live" test draws the second card
```

- The base full run was started before the test edit and compiled the
  file after it: it passed 2390, the same as the branch. So it is not a
  base count. The base count is the file alone, run with the file put
  back to b7895fdc after the commit (`git checkout b7895fdc -- <file>`,
  then `git checkout HEAD -- <file>`): 67 tests, against 70 on the
  branch.
- Row 5 checked before the trap was written: a scratch widget test
  (outside the tree) pushed a `MaterialPageRoute` whose builder throws.
  Output: `thrown by push: null`, `reported from the build: Bad state:
  the build threw`, `push future rejected with: null; answered:
  false`. The trap went in after that.
- Mutations 3-6 also turn T062's account and settings tests red: they
  share `pausedDuring` with `_runCovered`. Only mutations 1 and 2 are
  unique to the new tests, since only they touch `_runCovered`.
- The `+` path's empty note when its push fails (plan Risks) was not
  exercised: the tests tap a card only.
