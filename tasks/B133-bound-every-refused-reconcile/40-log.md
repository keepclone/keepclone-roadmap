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
