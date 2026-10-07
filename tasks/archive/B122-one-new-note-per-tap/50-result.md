# Result — B122

## Commit

Tip e1df3666 on e0c09c62; rebased by the lead onto main b8eebf11 as 07a4b0fd.

```text
fix(notes): open one new note when + is tapped twice in quick succession

Nothing stopped a second tap on the list's + while the first new note
was being made, labelled or pushed, so two quick taps made two notes
and stacked two editors. The tap is now ignored from the first tap
until the editor's route returns, and released on every way out.

Closes B122
```

## Summary

`_writeANewNote` in the notes list now holds a plain `bool`,
`_writingANewNote`, from the tap until the editor's route returns. A
tap while it is set returns at once: no message, nothing queued, `+`
drawn as before, the way `_labelling` and `_storingLayout` treat a
second tap. It is cleared in `finally`, so a refused or throwing
`CreateNote`, a screen gone before the push, a push that could not
open and an editor closed all release it. What the function sends, in
what order, and its sentences are unchanged.

Steps the lead took over: the status changes (`roady task start` /
`roady task review` were not run), and the commit, made on
`fix/B122-one-new-note-per-tap` with the lead's passed-on permission.

## Acceptance Criteria

| Criterion | Evidence |
| --- | --- |
| Two taps while `CreateNote` is out: one `CreateNote`, one editor | Test "+ tapped twice in quick succession while the note is being made, makes one note and opens one editor": `CreateNote` held by `_Holding<Command_CreateNote>`, two taps a frame apart, then released. Passes; with the guard check removed it fails with `Found 2 widgets with type "NoteEditorScreen"`, and with `CreateNote ... length: <2>` (40-log.md). Editors are counted with `skipOffstage: false`, so one under another counts. |
| The same in a label's view while `AddLabel` is out | Test "… in a label's view, while the label is being put on, makes one note, labels it once and opens one editor": one `CreateNote`, one `AddLabel`, one editor. Passes; fails without the guard check in the same two ways. |
| Every way the path ends releases the guard | Four tests under "after a + that has ended, the next + makes a note and opens it": a refused `CreateNote` (`AccountFull`), a throwing one, an editor that closed itself because its first read found the note gone, and an editor left with back. Each then taps `+` and finds two `CreateNote`s and one editor. All pass; with the release removed (`finally {}`) all four fail with `length: <1>`. |
| `notes-list.md` says a second tap is ignored | New paragraph after the `+` paragraph in `mobile/doc/architecture/notes-list.md`: "A second tap on `+` is ignored while a new note is being made and its editor is open". `git grep "second tap on" e0c09c62 -- mobile/doc/architecture/notes-list.md` finds nothing on the base. |
| The mobile gate is clean | `fvm dart format .`: 0 changed. `fvm flutter analyze`: No issues found. `fvm flutter test`: `+1766: All tests passed!`. `cairn arch check`: no findings. |

## Changes

```yaml
mobile/lib/notes/list/notes_list_screen.dart:
  _writingANewNote: the flag, documented beside the other two guards
  _writeANewNote: returns at once while the flag is set; sets it; the
    unchanged body in try/finally, which clears it
mobile/test/notes/list/notes_list_new_note_test.dart:
  _Keep: can refuse or throw on its first CreateNote, and refuse its
    first note read as NoSuchNote (the editor then closes itself)
  _Holding<T>: holds the answer to any one command type until
    `release` completes; the existing AddLabel test uses
    _Holding<Command_AddLabel>
  _editors: finds editors offstage too
  two double-tap tests, four release tests
mobile/doc/architecture/notes-list.md: the paragraph on the second tap
```

## Tests

- `fvm dart format .`, `fvm flutter analyze`, `fvm flutter test`,
  `cairn arch check`: see the last criterion.
- Each new test was run against a broken guard (40-log.md).

## Device check

None planned: the plan judged the window too short to reach by hand
reliably, and the widget tests drive the real button. Not run; no
device was available to this session.

## Documentation

- `mobile/doc/architecture/notes-list.md`: the second-tap paragraph.
- No trap added: the guard follows the pattern of the two guards beside
  it and its tests say what breaks it.

## Follow-up

- A push over the list that throws is still not reached by any test
  (`T111` covers its sentence). `OpenNotesView.pausedDuring` catches
  that throw, so `_writeANewNote` returns normally and the guard is
  released as after an editor left with back.
