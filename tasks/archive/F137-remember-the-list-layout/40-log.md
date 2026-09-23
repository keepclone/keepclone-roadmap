# F137 — log

## Baseline (branch cut at d2fa348, before the first edit)

```yaml
fvm dart format .:     Formatted 176 files (0 changed)
fvm flutter analyze:   No issues found!
fvm flutter test:      no failure of its own; the first run reported
                       +1122 -4 only because the new tests were being
                       written while it compiled, and a rerun named all
                       six failures as this task's own red tests (below)
grep "not persisted":  notes_list_screen.dart:74, the stale comment
grep setNoteLayout:    0
grep "_columnCount = _columnCount": notes_list_screen.dart:633
diff core frontend mobile/packages: empty
```

## Plan corrected

- Definition of done expected `grep -rn "setNoteLayout" mobile/lib | wc
  -l` to answer 2. It answers 3: the method, the `Command.setNoteLayout`
  it sends on its own line, and the one caller — `setNoteSort` answers
  3 the same way. The line was a miscount, not a symptom; corrected in
  `30-plan.md`.

## Red first

Against the unchanged `lib/`, all six new or changed tests failed:
the four in `notes_list_screen_test.dart`, the layout test in
`notes_list_selection_test.dart`, and the refused-writes walk in
`no_secret_is_rendered_test.dart` (no layout sentence).

Then each load-bearing mutation was applied to the finished
`notes_list_screen.dart`, the one test run, and the file restored
(`F137-mutate.py` in the scratchpad):

| test | mutation | red with |
|---|---|---|
| the list opens in the layout this device carries | `_start` drops `_layout = settings.device.noteLayout` | `Expected: a value > <200.0> Actual: <200.0>` |
| the column toggle stores the other layout, once, and lays the list out in it | `setNoteLayout(_layout)`, the layout in force | `Expected: <NoteLayout.list> Actual: <NoteLayout.grid>` |
| a layout the core will not store leaves the list as it was, and says so | `setState(() => _layout = chosen)` before the write | `Expected: <200.0> Actual: <400.0>` |
| the layout chosen is the one the list opens in next | the toggle flips in `setState` and writes nothing (the toggle this task replaced) | `Expected: a value > <200.0> Actual: <200.0>` |
| the layout a layout stored after the screen went touches nothing | the `if (!mounted) return;` after the write dropped | `setState() called after dispose()` |

## Review round: four tests the first pass lacked

The review's verdict was "fix first, tests only": four behaviours had
no test that a mutation would fail. Added, each seen red against its
mutation on the finished code (`F137-mutate2.py`), then restored:

| test | mutation | red with |
|---|---|---|
| after a refused layout the toggle stores the next one | `_storingLayout = false` moved out of `finally` onto the success path | `Expected: <NoteLayout.list> Actual: <NoteLayout.grid>` |
| the trash is drawn in the layout chosen under Notes | `TrashView(columnCount: 2)` | `Expected: a value > <200.0> Actual: <200.0>` |
| the layout: a second tap while the layout is being stored sends nothing (`_Withholding`) | `if (_storingLayout) return;` dropped | `Expected: <1> Actual: <2>` |
| a retried settings read opens in the layout it answers | the retry skips `noteLayout` (`if (!_couldNotStart)` around the read) | `Expected: a value > <200.0> Actual: <200.0>` |

`notes-list.md` claimed the list "never opens in a default it then
leaves". Before `Settings` answers, the app bar is already drawn and
the toggle's icon is the default's; only the cards wait. The paragraph
now says that, and that a retried read reads the layout again.

Rebased onto c79ead4 (B090, core only; no conflict). Gate after the
rebase: format 0 changed, analyze no issues, +1131 all passed; the
greps as before (nothing, 3, nothing, empty).

## Decisions inside the plan

- "the column toggle is the shell's and asks the core nothing" is
  inverted, under the name "the column toggle stores the other layout,
  once, and lays the list out in it": same arrange, the assertion on the
  commands turned from none to exactly one `SetNoteLayout(list)`.
- The after-the-screen-went test is in `notes_list_selection_test.dart`,
  group `the layout`, beside the sort's twin, because `_Withholding`
  lives there. The plan's file list names only the screen test; putting
  it there would have been a third copy of a withholding fake, which
  T063 already counts as one too many.
- The no-secret walk: `SetNoteLayout` joins the refused writes, and the
  refused-list test taps the toggle after asserting the sort's sentence
  (`_toggleTheLayout`), then asserts the layout's. Tapping it inside
  `_walkTheBatchBar` would replace the sort's snackbar
  (`removeCurrentSnackBar`) before the test could see it.
