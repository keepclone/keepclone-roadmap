# F149 — result

## Commit

```text
feat(labels): give a note made in a label's view that label

In a label's view the list's + made a bare note, so what was written
there was not in the label and left the view it was written from; Keep
puts the label on from the start, its chip on the empty note. The list
now sends AddLabel after CreateNote and before the editor's OpenNote,
so the label is written outside any session and Undo never takes it
off. A label is not content: the note left empty is still discarded.
A refused label is said and the editor opens on the bare note.

Closes F149
```

## Summary

`+` in a label's view creates the note, puts the view's label on it
(by the filter's id), and only then pushes the editor, which draws the
chip on its first read. Notes and Archive are unchanged. The order is
the point: `AddLabel` on an open note is an undo step, on the closed
note `CreateNote` leaves it is a stored write. Look at
`_writeANewNote` and the new test file.

## Changes

```yaml
mobile/lib/notes/list/notes_destination.dart:
  labelId: the filter's label id, null outside a label's view;
  isLabel now reads it
mobile/lib/notes/list/notes_list_screen.dart:
  _writeANewNote: reads _showing.labelId at the tap; after CreateNote
    awaits _labelTheNewNote, then pushes the editor; doc comment says
    why the label precedes the editor
  _labelTheNewNote: AddLabel; a refusal or throw is said, never returns
    early
  _sentenceForRefusedLabel: the label sheet's one-note sentences
mobile/test/notes/list/notes_list_new_note_test.dart: new; a stateful
  in-file fake over FakeCoreClient(answering:) and T1-T6
mobile/doc/architecture/notes-list.md: "One screen, several
  destinations" says what + does per destination; trap
  "A new note's label goes on before its editor opens"
```

## Tests

```yaml
new: 10 widget tests (T1-T4, T5 x2, T6 x4); red on main for T1, T2, T4,
  T6; T3 and T5 red under the plan's mutations (40-log.md quotes each)
gate:
  cd mobile && fvm dart format .: 0 changed
  cd mobile && fvm flutter analyze: No issues found!
  cd mobile && fvm flutter test: 1457 passed (baseline 1447 + 10)
  cairn arch check: 10 notices, as the baseline
  boundary diff (core, packages, editor, test/support, frontend): empty
emulator: skipped - no core library in the worktree (40-log.md)
phone: nothing a physical phone has to check
```

## Documentation

`mobile/doc/architecture/notes-list.md` only. `editor.md` is left
alone: the editor is unchanged and reads the label like any other.

## Follow-up

Findings to file:

- The fake core answers synchronously, so a label sent without an
  await beside the push passes every test here (the editor's
  `OpenNote` goes a frame later). Only the doc comment and the trap
  hold the await. A fake whose answers can be held would let a test
  pin it; `test/support/` was out of this task's bounds.
