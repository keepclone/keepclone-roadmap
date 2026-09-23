# Log — B087

## Drift against the plan (written at eeb7e5d, executed at 044e912)

F141, T068, T073, B095 and D017 landed between the two. The plan holds;
only line numbers moved:

```yaml
unchanged: application.rs (write() :344, write_and_follow :220,
           moves_the_account :650), application/notes.rs (whole file),
           editor.rs note_id_of :433, edit() :142
moved:     application_editor.rs, the test whose premise is the bug:
           :1249 -> :1316 (T068 added row tests above it)
           editor.rs undo/rewind: :197/:208
           mobile editor.md "a keystroke in flight": :418
same:      open_note_editor_test.dart :828 and :925
wire:      T068's Note.newline_keys and row ids, F142's LabelsChanged,
           B076's LabelNameInUse.label_id were all already in the
           committed bindings; the regeneration moved only NoteInTrash
           and the index shift after NoteNotInTrash
```

## Baseline (before any edit)

```yaml
core:   fmt clean, clippy clean, 1036 passed / 0 failed / 39 ignored
mobile: format 0 changed, analyze clean, 1352 tests passed,
        packages/keepclone_core analyze clean
greps:  Failure_NoteInTrash 0; NoteInTrash in application-api.md 0;
        'in the trash' stand-in at :828 and :925; the old test at :1316
```

## Red first

The src half (application.rs, notes.rs) set aside, the variant kept so
the tests compile: all eight new editor tests and two of the three new
list tests went red for the reason they name (an accepted edit, an
accepted SetPinned, a second push of the note). The two guards
(`an_edit_the_trash_does_not_refuse_answers_as_it_did`,
`the_ways_out_of_the_trash_a_move_and_a_read_answer_as_they_did`) are
green on both sides by design; their mutations are below.

## Mutations (each applied to the finished code, then restored)

```yaml
drop Edit from the list:          red (6 editor tests)
take the stamp once, at OpenNote: red (the pulled-while-open test, the
                                  undo test). The first version of this
                                  mutation kept the set in a static the
                                  two shells shared, so the other
                                  device's trash marked it here and the
                                  pulled test stayed green; keyed per
                                  Application it goes red
invert the stamp test:            red (the restored test and many more)
drop Undo from the list:          red (the undo test)
let a refusal spend the undo step: survived at first — the test only
                                  looked at the note after the restore,
                                  where a spent step and an unspent one
                                  both read "". The test now reads the
                                  note while trashed (still "milk",
                                  can_undo); red
route pictures around the check:  red (the picture tests)
drop SetPinned/SetArchived/SetColour/AddLabel/RemoveLabel:
                                  red, each on its own
answer the refusal as Done:       red (8 tests)
put Restore on the list:          red (the ways-out test and 8 more)
refuse on a failed read:          red (the guard; NoSuchNote for Trash)
remove the no-op from trash():    red (the second-trash test)
shell: _afterRefusal skips the reconcile for Failure_NoteInTrash:
                                  red (both renamed F140 tests)
```

## Notes

- `OpenNote` is needed before `Note` on a trashed note in the ways-out
  test: `Note` of a closed note is `NoteNotOpen`, as for a live one.
- The no-op `Trash` answers `Done` through `write_and_follow`, so for a
  note an editor holds open it still raises that editor's
  `NoteChanged` (as a `SetPinned` to the value it already has does). No
  view event: the card diff finds nothing.
- The host measure (`fvm flutter test tool/measure`) was not run: the
  plan names it only if the per-keystroke read were suspected, and no
  gate names it.
