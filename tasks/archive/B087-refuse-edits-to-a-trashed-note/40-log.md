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

## Review (fresh reviewer, 2026-09-24)

On `review/B087`, from `65029f1`; squashed to one commit on `044e912`,
`6a34cb1`, the executor's message unchanged.

### Gates (on 65029f1, and the core gate again on 6a34cb1)

```yaml
core:     fmt --check clean; clippy --all-targets -D warnings clean;
          cargo test --no-fail-fast 1046 passed / 0 failed / 39 ignored
          (the same on 6a34cb1); cargo build -p keepclone-flutter builds
bindings: flutter_rust_bridge_codegen generate: git status empty after it,
          the committed halves are byte for byte the generator's;
          collision check prints nothing (4 benign 'randomly pick one')
mobile:   dart format 0 changed; flutter analyze clean; flutter test
          1352 passed; packages/keepclone_core analyze clean
greps:    Failure_NoteInTrash 3; NoteInTrash in application-api.md 7;
          no 'in the trash' stand-in; the old test gone; the boundary
          diff (account/, sync, document, api.rs, wasm, mobile/lib) empty
```

### Mutations (scripted, applied to the finished code, restored)

```yaml
drop Edit from the list:              red, 6
stamp taken once per session and cached (first check), not re-read:
                                      red, 7 (the pulled-while-open
                                      test and the undo test among them)
invert the stamp test:                red, 136
drop Undo:                            red, 1 (the undo test)
drop Redo (not in the plan's table):  red, 1 (the undo test)
a refusal spends the undo step:       red, 1 (the undo test)
route pictures around the check:      red, 2
drop SetPinned / SetArchived / SetColour / AddLabel / RemoveLabel:
                                      red, 1 each (the list test)
answer the refusal as Done:           red, 8
put Restore on the list:              red, 9
refuse on a failed read:              red, 1 (the guard)
remove the no-op from trash():        red, 1 (the second-trash test)
shell: _afterRefusal returns early on Failure_NoteInTrash:
                                      red, 2 (the renamed F140 tests)
```

### Measurement (scratch test, release, not kept)

A 200-line note open, 5 rounds of 400 one-character keystrokes, a fresh
view read before each and only the Edit timed; two runs with the check
and two with Edit taken off the list, interleaved.

```yaml
keystroke, round 0..4, with:     1.40 2.56 3.72 4.87 6.15 ms
                                 1.27 2.26 3.35 4.43 5.62 ms
keystroke, round 0..4, without:  1.21 2.34 3.51 5.04 5.71 ms
                                 1.28 2.44 3.59 4.76 6.19 ms
a whole Command::Note read:      0.18-0.21 ms (an upper bound for the
                                 stamp read, which builds the same Note)
```

The two arms differ by less than two runs of one arm do: the read is in
the noise. What is not: a keystroke costs about 2.9 µs more for every
keystroke typed before it in the session, with or without the check —
1.3 ms at 0, 6 ms after 1,600. Not this task's; left to the lead.

### Re-derived

- The list against every Command: nothing else writes into one note.
  PurgeLabel's strip, TrashLabel and the label merges are the label's
  (boundary); RetryHeld re-sends what was written; AcknowledgeNotice
  touches no note; MoveNote writes the rank and stays allowed (V3);
  CreateNote names none. There is no batch command.
- A failed read: for an open note `Account::note` answers the session's
  and cannot fail; for a closed one the command's own path reads the
  same stored note and fails the same way, naming the real cause.
  Running the command is the right fallback; refusing would misname it.
- A second Trash answers Done and raises NoteChanged to an editor that
  holds the note open (write_and_follow); the editor re-reads an
  unchanged note. Harmless, as the result says.
- A pass's merge into a trashed note is not refused: the check is in
  write() only.
- The executor's finding holds and the shipped app shows it: a probe
  (not kept) opened a trashed note fresh, sent Restore (the editor's
  snackbar Restore, F140), and read can_undo = true; Undo answered
  Edited and the note was back in the trash with its first stamp; Redo
  then answered NoteInTrash. Restore goes through the session's
  apply_to_note, which records every register as an undo step. A fix is
  in account/, outside this task; application-api.md now says it
  rather than claim the pre-trash step is next after any restore.

### Changes

- application-api.md: the undo sentence says the pre-trash step undoes
  after a restore pulled from elsewhere, and that a restore sent here
  is its own undo step; the trashed_at entry says "every edit", not
  "every write" (Restore and MoveNote are writes it answers).
- notes.rs: one doc comment reflowed.
