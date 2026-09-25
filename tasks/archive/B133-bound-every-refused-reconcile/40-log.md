# Log — B133

## Baseline at 26eabe0 (branch fix/B133-bound-every-refused-reconcile)

```yaml
fvm dart format .:    "Formatted 215 files (0 changed)"
fvm flutter analyze:  "No issues found!"
fvm flutter test:     "+1505: All tests passed!"
cairn arch check:     "10 findings (unused)" — all core/doc/slices notices
                      (may_depend_on ... no import goes through any of its via)
grep Timer|Duration open_note_editor.dart: nothing
grep "^  [a-zA-Z]*,$" open_note_editor.dart: 37 automatic, 41 refused,
  44 remote, 48 notOpen
```

## Each new test, red under its mutation

Every fake refusing "for ever" stops after 20 refusals (then answers),
so a loop shows as 21 and the test ends. Each mutation was applied to
the finished code, the test run, the mutation reverted.

```yaml
(a) reconcile's catch back on _afterRefusal:
  "a remote change whose read is refused as a fault ..."  Expected: <1> Actual: <21>
(b) same mutation:
  "a keystroke refused because the account closed ..."   Expected: <1> Actual: <21>
(c) open()'s catch back on _afterRefusal:
  "a first read refused as a fault is sent once ..."
  Expected: ['OpenNote', 'Note'] Actual: ('OpenNote', 'Note', 'Note')
(d) refresh()'s catch back on _afterRefusal:
  "a repaint whose read is refused as a fault asks no other"  Expected: <1> Actual: <2>
(e) the `&& !reopened` condition dropped:
  "a session a reopen did not open is reopened once"  Expected: <1> Actual: <21>
(f) the hold's onError back on _afterFailure:
  "a caret hold refused as a fault asks no read ..."  Expected: <1> Actual: <21>
(g) the hold's ViewOutOfDate arm asks nothing:
  "a caret hold refused on a view the core moved asks the read ..."  Expected: <1> Actual: <0>
(h) `unreadable` dropped from _reconcileWhenReady's gate:
  "an edit refused after the lock landed asks no read"  Expected: <0> Actual: <1>
(i) _show no longer clears the refusal:
  "a read that answers after the lock takes it away"  Expected: false Actual: <true>
s1 the _followTheLock listener not added:
  "a read refused as a fault locks the fields and says so once ..."
  Found 0 widgets with text "This note could not be read, so it cannot be ..."
s2 never the clause (actLost ignored), and separately NoAccount not in
  the account's arm (the generic sentence): both
  "a keystroke refused because the account closed says the account ..."
  Found 0 widgets with text "This device is no longer signed in, so this ..."
s3 _couldNotOpen reads only trouble:
  "a first read refused as a fault says it could not be opened ..."
  Found 0 widgets with text "This note could not be opened."
s4 leave() returns at once while unreadable:
  "back from the locked note leaves, closing the session once"  Expected: <1> Actual: <0>
```

- **(c) is red on one read, not on the cap** as the plan expected: with
  the reconcile's own catch classified, open()'s refusal on
  `_afterRefusal` asks one reconcile, whose read is then classified and
  locks. The cap is reached only with (a)'s mutation as well. Still a
  count, still red; the plan's "the count reaches the cap" was written
  against the tree before the reconcile changed.
- **`reopened` is the reconcile's reason, not a flag.** The plan's "this
  read followed a reopen that answered" is taken as "the reconcile was
  a reopen" (`reason == notOpen`): a reopen refused `NoteNotOpen` is
  not cured by another reopen either, and a flag set only when the
  OpenNote answered would leave that case looping. open() passes true
  (it always sends OpenNote first), refresh() false.
- **A hold refused `ViewOutOfDate` or `NoteNotOpen` still asks a read,
  per the plan's hold row.** A core refusing the view it just handed
  over, or a hold as not open right after a reopen that answered,
  would still loop through the draw; both are core defects no probe
  showed, and the plan names them curable. Recorded in the result.

## Review round 2 (reviewer on b761f8d; fixes amended into the one commit)

main had not moved (`26eabe0`), so no rebase was needed.

```yaml
F1 the more sheet on a locked note failed silently or wrote through it:
  fix: _trash and _openLabels say the lock's sentence and return while
    unreadable; _changed returns the kept refusal without writing (one
    line, so gated here as the lead chose)
  red before the fix:
    "the more sheet's Delete says the lock and trashes nothing":
      Found 1 widget with text "Delete note?" ... none were expected
    "the more sheet's Labels says the lock and writes nothing":
      Found 1 widget with text "Label note" ... none were expected
    "a colour picked in a sheet left open under the lock writes nothing":
      Expected: an empty iterable
      Actual: (Command.setColour(noteId: note-1, colour: #FFF8B8))
F2 a greyed pill said the lock's sentence over "could not be opened":
  fix: _onDisabledTap reads `trashed || (isOpen && unreadable)`
  red before the fix (s3 with a Pin tap added):
    Found 1 widget with text "This note could not be read, so it cannot be ..."
F3 comments made false: _refusedAnAct, _endsWhenGone, readRefusal
  reworded to what holds (readAgain still reads for the more sheet's
  heading while locked). editor.md's section gains the more sheet and
  the sheet-left-open case; it says the label sheet writes over the
  screen's client and is not gated.
F4 tests for mutations that stayed green (applied together, reverted):
  X1 note-body Listener back to `trashed` only:
    "a tap on the locked note says it again":
      Found 0 widgets with text "This note could not be read, so it cannot be ..."
  X2 _putBack() taken out of _cannotRead (editor test):
    "a word the keyboard holds open ends at the lock":
      Expected: <TextRange(start: -1, end: -1)> Actual: <TextRange(start: 5, end: 8)>
  X3 unfocus() and `_formatting = false` taken out of _followTheLock:
    "the lock takes the focus and closes the formatting strip":
      Expected: false Actual: <true>
  X4: not taken (optional)
  nit: s1 taps find.byTooltip('Pin')
```

- The label sheet itself, left open when the lock lands, still writes
  over the screen's client: that is not `_changed`'s path, so the one
  line does not reach it. Added to the findings rather than widened.

### Done gate, round 2

```yaml
fvm dart format .:   "Formatted 215 files (0 changed)"
fvm flutter analyze: "No issues found!"
fvm flutter test:    "+1524: All tests passed!" (1505 + 19)
cairn arch check:    "10 findings (unused)" — same as the baseline
git diff --stat 26eabe0 -- core mobile/packages frontend mobile/lib/sync mobile/lib/auth mobile/lib/main.dart: empty
grep Timer|Duration open_note_editor.dart: nothing
grep sentences: say_why_disabled.dart:120 (could not be read), :119 (no longer signed in)
grep "^  [a-zA-Z]*,$" open_note_editor.dart: 37 automatic, 41 refused, 44 remote, 48 notOpen
git diff --stat 26eabe0 -- mobile/test/notes/editor/note_purged_elsewhere_test.dart: empty
```
