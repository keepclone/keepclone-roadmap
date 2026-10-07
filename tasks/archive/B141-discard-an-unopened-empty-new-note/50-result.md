# Result: B141

## Commit

Committed as bed70a1f on `fix/B141-discard-an-unopened-empty-new-note`
(parent 1e4679be, main's tip with D029, D035, B159 and B174), under
the permission the lead passed on:

```text
fix(editor): discard an empty new note that could not be opened

Back from a new note whose first read was refused read the note again
on the way out; the refusal answered "keep", so an empty card stayed
in the list. A note never drawn took no input and holds no picture
this screen put there, so it is now trashed without that read.
"Empty note discarded" was also said when the core refused the trash;
it is now said only when the trash was taken.

Closes B141
```

## Summary

`OpenNoteEditor.leave()` (`mobile/lib/notes/editor/open_note_editor.dart`)
changed in two lines:

- A new note with no words that was never drawn (`!isOpen`) counts as
  empty without `_readHoldsNothing`: no `Note` read is sent on the way
  out, so a refused read no longer keeps it.
- For every empty new note, `leave` answers what `_asked` answered for
  `Trash`, so a refused trash answers false and the screen pops saying
  nothing.

The screen (`note_editor_screen.dart`) is unchanged: it already says
"Empty note discarded" only on `true` and pops either way. Delete on a
note that could not open already said the lock's sentence (since
`B142`); B159's test of it now also checks that no trash window is
read.

The unread discard rests on no pick starting before the first draw;
an editor test pins that: while the first read is out, `holdLeaveFor`
answers false and `attachPicture` sends nothing.

Steps the lead's brief took over: the status changes (`roady task
start`, `roady task review`) are not run; the lead commits the store.
The commit in the worked repository is made under the maintainer's
permission passed on by the lead.

## Acceptance Criteria

- **First read refused (`Internal`), then back: trashed, no read,
  said.** Editor test "a first read refused as a fault, then back:
  closed and trashed, with no read, and said to be discarded": the
  commands sent by `leave` are exactly `[CloseNote, Trash]` and it
  answers true. Screen test "one that could not be opened is discarded
  unread, and it says so": one `Trash`, no `Note` read after back, the
  screen gone, "Empty note discarded" shown. Both red at the base
  (`Expected: true / Actual: <false>`; `Trash` length 0).
- **A new note holding a picture is still kept.** The `B120` tests
  ("a picture keeps a new note on the way out", "a new note of
  whitespace holding a picture is kept", "leaving waits for a pick")
  are unchanged and green.
- **A discard the core refuses ends quietly, for a note that never
  opened and one that did.** Editor: "a trash refused as well, as the
  core refuses every command once the account has closed, is not said
  to be a discard" (never opened; `CloseNote` and `Trash` refused
  `NoAccount`, `leave` false, sent `[CloseNote, Trash]`) and "a drawn
  empty new note whose trash is refused is not said to be discarded"
  (sent `[Note, CloseNote, Trash]`, false). Screen: "an empty one whose
  trash is refused leaves, and says nothing" and "one that could not be
  opened, its trash refused as the account closed, leaves and says
  nothing more" (one `Trash`, screen gone, no sentence). All four red
  at the base (the drawn ones: `Expected: false / Actual: <true>`, and
  "Empty note discarded" found; the never-opened ones: a `Note` read
  first and no `Trash`).
- **Delete in the More sheet of a note that could not open says the
  lock's sentence and sends no `Trash`.** Screen test "on a note whose
  first read was refused, the more sheet's Delete says the lock, and
  asks and trashes nothing" (B159's test, with this task's
  `TrashWindow` check folded in): the lock's sentence shown, no
  "Delete note?", no `TrashWindow`, no `Trash`, screen still up. Green
  at the base (the behaviour is `B142`'s); see Tests for the check
  that it can fail.
- **`editor.md`** — "A new note's pictures are read before it is
  closed, after the pick answers" now says the sentence follows the
  trash's answer, and has a paragraph "A new note never drawn is
  discarded without a read"; the lock section's "`B140`'s" clause now
  says what Delete does before the first draw and that back discards
  the note unread. `git diff 1e4679be -- mobile/doc/architecture/editor.md`.
- **Analyze clean, tests green.** See Tests.

## Changes

- `mobile/lib/notes/editor/open_note_editor.dart` — `leave()` skips
  the read for a note never drawn and answers the trash's answer; its
  doc comment says both; `_readHoldsNothing`'s comment says it is asked
  only of a drawn note.
- `mobile/test/notes/editor/open_note_editor_test.dart` — group "a new
  note that never opened is discarded unread" (four tests, one of them
  that no pick or picture is taken while the first read is out), one
  test for a drawn note's refused trash, and two command predicates.
- `mobile/test/notes/editor/note_editor_screen_test.dart` — three
  tests in "backing out of a note this screen made", and the
  `TrashWindow` check added to B159's Delete test in the lock group.
- `mobile/doc/architecture/editor.md` — the two places above.

## Tests

```yaml
cd mobile && fvm dart format .:     0 changed of 221 files
cd mobile && fvm flutter analyze:   No issues found!
cd mobile && fvm flutter test:      +1813, All tests passed!
cairn arch check:                   no findings
```

All four at 1e4679be plus this commit.

At the first base (d666ebff with only the new tests): 6 failures, the
six tests named red above; the pinning tests passed.

The tests green at the base were run against deliberate mutations,
each reverted:

- `leave` discarding any never-drawn note, not only a new one
  (`(!justCreated && isOpen)`): "a note this screen did not make, never
  drawn, is closed and nothing more" failed.
- `_trash` saying the lock only on a drawn note (`unreadable &&
  isOpen`): the Delete test failed. These two ran together at d666ebff:
  1805 passed, 2 failed.
- `holdLeaveFor` and `_takesPictures` checking `!_trashed && !_gone &&
  !unreadable` in place of `acceptsEdits` (the reviewer's mutation):
  "while the first read is out, no pick is held and no picture is
  taken, so nothing can have put content into it" failed, `Expected:
  false / Actual: <true>`; 1812 passed, 1 failed, at 1e4679be.

No device check: see below.

## Documentation

`mobile/doc/architecture/editor.md` as above. `notes-list.md:690`
("a label is not content, so the note left empty is still discarded")
stays true and is left alone.

## Device check

None: the plan names no device step, and a refused first read cannot
be brought about on a phone on demand.

## Follow-up

None.
