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

Tip: `0cddf6b` on `feat/F149-new-note-carries-its-label`, base
`6103f86` (rebased from `468176d`).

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
  in-file fake over FakeCoreClient(answering:), a CoreClient wrapper
  that holds AddLabel's answer back, and T1-T6 plus the held-answer
  test
mobile/doc/architecture/notes-list.md: "One screen, several
  destinations" says what + does per destination; trap
  "A new note's label goes on before its editor opens"
```

## Tests

```yaml
new: 11 widget tests (T1-T4, T5 x2, T6 x4, and "opens no editor while
  the label is still being put on"); red on main for T1, T2, T4, T6;
  T3, T5 and the held-answer test red under their mutations (the last
  under an unawaited label); 40-log.md quotes each
gate:
  cd mobile && fvm dart format .: 0 changed
  cd mobile && fvm flutter analyze: No issues found!
  cd mobile && fvm flutter test: 1458 passed (baseline 1447 + 11)
  cairn arch check: 10 notices, as the baseline
  boundary diff against the base 6103f86 (core, packages, editor,
    test/support, frontend): empty
emulator: skipped - no core library in the worktree (40-log.md); walked
  on main at 26eabe0 on 2026-09-25, see Device check
phone: nothing a physical phone has to check
```

## Documentation

`mobile/doc/architecture/notes-list.md` only. `editor.md` is left
alone: the editor is unchanged and reads the label like any other.

## Follow-up

Findings to file:

- `mobile/test/notes/list/notes_list_back_test.dart`'s `_Keep`
  (around line 60) keeps a labelled note out of Notes
  (`ViewFilter_Notes() => !note.archived && note.labelId == null`);
  the core admits every live unarchived note to Notes, labelled or
  not (`views.rs`). Pre-existing; the tests there do not depend on it
  yet.
- The editor's `Empty note discarded` snackbar
  (`note_editor_screen.dart` `_leave`, ~197) is shown with
  `showSnackBar` without removing the current one, so it queues behind
  a snackbar already showing (for instance a refused label's sentence)
  instead of replacing it. Editor territory.

## Device check

```yaml
date:    2026-09-25
by:      the lead's agent
build:   a debug build of main at 26eabe0, APK sha256
         461aac5d51116b3d16fdd98ba1a854e723551fb84fd4b0cfcb24a382c685bcdd
device:  emulator-5554
frames:  {keepclone}/screenshots/26eabe0
```

- **`+` in `ug`: PASS.** The empty editor shows the `ug` chip.
  Frame: `F149-new-note-chip.png`.
- **Back on that empty note: PASS.** "Empty note discarded", no card,
  and the view stays `ug`. Frames: `F149-back-discards.mp4`,
  `F149-back-discards-toast.png`.
- **`+` in `ug`, type, back: PASS.** The note is in `ug` with its
  chip. Frames: `F149-typed-with-chip.png`,
  `F149-kept-in-label-view.png`.
