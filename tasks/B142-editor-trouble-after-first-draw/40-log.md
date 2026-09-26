# Log — B142

Branch `fix/B142-editor-trouble-after-first-draw`, cut from `417cf6b`
(main with B132 landed). Status moves are the lead's; not touched here.

## Baseline at 417cf6b

```text
cd mobile && fvm flutter test      01:36 +1568: All tests passed!
cairn arch check                   10 findings (unused)
grep -n "drawn nowhere" open_note_editor.dart
                                   264:  /// after the note is drawn is kept here and drawn nowhere yet.
grep -n "Timer\|Duration" open_note_editor.dart   nothing
grep -rn "\.trouble" mobile/test/  only open_notes_view_test.dart (the
                                   list's own trouble, not the editor's)
```

## Step 1: B132's diff and where it meets the widened lock

`git diff d172a3a 417cf6b -- mobile/lib/notes/editor` adds `finishing`
(`_left`), `holdLeaveFor`, `_picks`, `bringingPicturesIn`, and on the
screen `_editable => acceptsEdits && !finishing` driving every field
and control, `_followTheWayOut`, and `AppBar.bottom`.

- One predicate, no second gate: `unreadable` widens to read `_trouble`
  as well as `_readRefusal`; `acceptsEdits` already reads `unreadable`,
  and `_editable` reads `acceptsEdits`, so the trouble lock reaches every
  field and control B132 greys through the same expression. Nothing is
  added to `_editable`.
- `holdLeaveFor` refuses while `!acceptsEdits`, so a pick is not
  started on a note the trouble lock holds; `_takesPictures` reads
  `acceptsEdits` the same way. Both follow the predicate unedited.
- `_followTheLock` and `_followTheWayOut` are separate listeners on
  separate conditions; the lock's is reused, no second one is added.
- B142 draws nothing in the AppBar: `bottom` stays B132's bar.

## The fakes' knob

Both test files' fakes gain `stops`, a predicate over the command: a
command it matches throws `CoreUnavailable(stopped)` from the answering
closure, which the typed extension (`reading`/`doing`, `async`) turns
into a failed reply future — how the bridge's typed calls meet a
stopped actor, and how `devices_screen_test.dart` already throws it.
Nothing existing is loosened. Tests that stop "everything" use
`_allButClose`: a stopped core fails `CloseNote` too, `leave()` then
throws out of `_asked`, and that is B153's ground, not this task's.

## Red at the base (tests in, lib at 417cf6b)

`fvm flutter test` on the two editor files: `+171 -20: Some tests
failed.` All 16 unit tests and 4 of 5 widget tests red; the fifth
("a caret hold that meets it alone says nothing") is green at the base
by design (at the base the hold's trouble was drawn nowhere either).

```text
keystroke           1742  Expected: false  Actual: <true>   (acceptsEdits)
caret move          1764  Expected: false  Actual: <true>
reconcile read      1781  Expected: <1>    Actual: <2>      (reads asked)
answered otherwise  1797  Expected: false  Actual: <true>
mark / checklist /  1808, 1821, 1834, 1847: Instance of 'CoreUnavailable'
  undo / pin          thrown out of the awaited act
refresh/readAgain/  1860, 1872, 1884: the same, thrown
  labelsOnFile
picture's read      Instance of 'CoreUnavailable' thrown out of
                    attachPicture after the picture went on (the
                    trace ends in the fake, no test-file frame)
hold alone          1915  Expected: null   Actual: <Instance of 'CoreUnavailable'>
                          (trouble)
logged once severe  1930  thrown out of refresh()
sends nothing more  1950  thrown out of setColour
stale trouble       1969  Expected: null   Actual: <Instance of 'CoreUnavailable'>
screen keystroke,   Found 0 widgets with text "The app could not reach its
  remote, tap again   own core, so ..."
screen pin          "The following CoreUnavailable was thrown running a test"
```

## Green

Same two files after the change: `00:18 +191: All tests passed!`

## Mutations

- **Lock dropped on an Edit failure** (`_afterFailure`'s non-refusal
  arm emptied): `+187 -4` — the unit keystroke, caret-move and
  "sends nothing more" tests and the screen's "a character typed" test
  fail. "logged once at severe" stays green: the `refresh()` it calls
  next locks on its own.
- **`_operation` rethrows after locking**: `+189 -2` — the mark and the
  checklist tests fail (the error escapes the awaited act).

Both reverted before committing.

## Gate at 3a64905

```text
cd mobile && fvm dart format .     Formatted 215 files (0 changed)
cd mobile && fvm flutter analyze   No issues found! (ran in 21.7s)
cd mobile && fvm flutter test      01:39 +1589: All tests passed!
grep -n "drawn nowhere" open_note_editor.dart        nothing
grep -n "Timer\|Duration" open_note_editor.dart      nothing
git diff --stat 417cf6b -- core/ mobile/packages/ mobile/lib/core/
  mobile/lib/sync/ mobile/test/support/ frontend/    empty
git diff --stat 417cf6b -- note_pictures.dart mobile/lib/notes/pictures/
                                                     empty
cairn arch check                   10 findings (unused)   (as at base)
```

## Plan corrected

- The plan's unit claim "the field back to what the note held with no
  region" does not hold for the routine it says to reuse: B133's
  `_putBack` writes back `_shown`, what the shell last accepted, so the
  field keeps the character typed with its region cleared (B133's own
  "a word the keyboard holds open ends at the lock" pins the same). The
  test asserts the cleared region and the edits not sent; the sentence
  says the character was not kept. Kept as the plan's reuse rule wants;
  carried as a finding.
- `_holdInTrouble` also logs nothing once the editor is locked: the
  plan's SD has a hold failing after the lock as "already locked", and
  a warning there beside the severe is noise.
