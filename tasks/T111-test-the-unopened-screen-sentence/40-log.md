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

## Review, 2026-10-18

Reviewer in its own worktree, detached at tip `dc816532` (base
b7895fdc). Exit: **accept**.

```yaml
criteria:
  - criterion: the sentence in one snack bar, nothing else said
    shown: yes
    by: mutation 1 (_say removed) -> red, 'Found 0 widgets with type
      "SnackBar"'; own probe, sentence cut to 'That screen could not be
      opened.' -> red, "Actual: ['That screen could not be opened.']"
  - criterion: the list still draws a change made elsewhere
    shown: yes
    by: mutation 3 (resume moved from the finally into the try) -> red,
      'Found 1 widget with type "NoteCard"' in the new test and T062's
  - criterion: one SEVERE record, error and stack trace, no note text
    shown: yes
    by: mutation 4 (stack trace dropped) -> red, 'Actual: <null>' in the
      new test and T062's two log tests
  - criterion: held by widget tests in mobile/test/notes/list/
    shown: yes
    by: the three probes above, each reverted; git diff empty after
  - criterion: format, analyze, test clean
    shown: yes
    by: 'Formatted 267 files (0 changed)'; 'No issues found!';
      '+2390: All tests passed!'; cairn arch check 'no findings'
boundaries:
  lib: git diff b7895fdc --stat names only the test file and
    notes-list.md; 118 insertions, 0 deletions
  T062 tests and _pumpOver: untouched (no removed line in the diff)
  test/support, dependencies: untouched
  sentence: asserted as the literal const _couldNotOpen
  docs: the one trap of row 5
real boundary: the list's own call, Navigator.of(context).push in
  _pushAndDrainOnReturn, reaches _RefusingNavigatorState.push; the path
  _runCovered -> _covered -> pausedDuring is the shipped one
trap claim: own probe, push's builder made to throw StateError('b'),
  card tapped under _pumpOver: 'thrown=Bad state: b severe=0
  sentence=0 errorWidget=1'. Build error reported, error widget drawn,
  no sentence, no SEVERE record: the claim holds. cairn context on
  notes_list_screen.dart lists it.
noticed: the trap binds notes_list_screen.dart only, as row 5 says;
  open_notes_view.dart (pausedDuring, the SEVERE half of its claim)
  would also fit. Not a finding.
```
- 2026-10-18 lead: review round 1 at dc816532, exit accept, 0 findings, reviewer ran its own probes. Rebased without conflict onto f435e901: tip 7d7281fb; mobile suites and cairn arch check rerun by the lead.
