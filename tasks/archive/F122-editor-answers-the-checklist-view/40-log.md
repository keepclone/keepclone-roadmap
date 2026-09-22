# Log

## Baseline, before the first edit

Branch `feat/F122-checklist-view`, cut from
`344a02b` (main's tip).

```yaml
cd core && cargo fmt --check:                         clean (exit 0)
cd core && cargo clippy --all-targets -- -D warnings: clean (exit 0)
cd core && cargo test:                                855 passed, 0 failed
regeneration moves nothing:                           0
a key holding two namespaced names:                   none printed
cd mobile && fvm flutter analyze:                     No issues found!
cd mobile && fvm flutter test:                        607 passed
grep keepclone_document|cfg( in messages.rs:          0
grep ChecklistRow in api.rs:                          0
grep uncheckedRows|checkedRows in mobile/lib:         0
git status --porcelain frontend:                      0
disk: / 89% used, 100G free; core/target empty at the start
```

`tool/measure` was also taken at the branch point, against the release
library, so the keystroke median has a before as well as an after
(the plan's `Order::of` twice risk). The numbers are under **Gate**.

## Dead ends and corrections

```yaml
the first baseline cargo test raced the first edit:
  it was started in the background and was still compiling when
  `messages.rs` gained the two fields, so it failed on
  `missing fields checked_rows and unchecked_rows`. The edits were
  parked as a patch, the tree restored to `344a02b`, the baseline taken
  again clean, and the patch re-applied. Nothing about the change; a
  note for whoever starts a long check in the background here.
```

## What can fail, proved

Each entry: the production line broken, the test that went red, the
output, restored afterwards.

```yaml
- defect: the rows are built in text order rather than in Checklist::of's
  how:    rows_of sorts its answer by `line` before returning it
  red:    |
    ---- after_a_drag_the_rows_read_in_the_new_order_and_the_lines_in_text
    assertion `left == right` failed
      left: [0, 1, 2]
     right: [2, 0, 1]
    ---- a_nested_row_names_its_parents_text_index_and_a_flat_row_names_none
    assertion `left == right` failed
      left: [ChecklistRow { line: 0, parent: None, context: false },
             ChecklistRow { line: 1, parent: None, context: false },
             ChecklistRow { line: 2, parent: Some(1), context: false }]
     right: [ChecklistRow { line: 1, parent: None, context: false },
             ChecklistRow { line: 2, parent: Some(1), context: false },
             ChecklistRow { line: 0, parent: None, context: false }]
    test result: FAILED. 31 passed; 2 failed

- control: the drag test's order check is the line that carries the claim
  how:     with the defect above still in, the one assertion
           `assert_eq!(naming(&note.unchecked_rows), [2, 0, 1])` deleted
  green:   |
    test after_a_drag_the_rows_read_in_the_new_order_and_the_lines_in_text
      ... ok
    test result: ok. 1 passed; 0 failed
  reading: nothing else in the file notices the order, so that assertion
           is what the claim rests on

- defect: a context row is not marked as one
  how:    `context: item.context` becomes `context: false`
  red:    |
    ---- a_run_of_ticked_nested_lines_is_headed_by_a_row_for_its_parent
    assertion `left == right` failed
      left: [ChecklistRow { line: 0, parent: None, context: false }, …]
     right: [ChecklistRow { line: 0, parent: None, context: true }, …]
    test result: FAILED. 32 passed; 1 failed

- defect: the nesting is dropped on the way across
  how:    `parent: item.parent.map(count)` becomes `parent: None`
  red:    |
    ---- a_nested_row_names_its_parents_text_index_and_a_flat_row_names_none
    assertion `left == right` failed
      left:  [… ChecklistRow { line: 2, parent: None, context: false } …]
     right:  [… ChecklistRow { line: 2, parent: Some(1), context: false } …]
    ---- a_run_of_ticked_nested_lines_is_headed_by_a_row_for_its_parent
    assertion `left == right` failed
      left:  [… { line: 1, parent: None }, { line: 2, parent: None }]
     right:  [… { line: 1, parent: Some(0) }, { line: 2, parent: Some(0) }]
    test result: FAILED. 31 passed; 2 failed

- defect: the lists are filled while the boxes are hidden
  how:    checklist_of drops its branch and answers note.checklist()
  red:    |
    ---- a_note_that_shows_no_checkboxes_answers_no_rows
    assertion failed: note.unchecked_rows.is_empty()
    ---- turning_the_boxes_off_empties_both_sections_again
    assertion failed: hidden.unchecked_rows.is_empty()
    test result: FAILED. 31 passed; 2 failed

- defect: the checked section answers the unchecked one
  how:    `checked_rows: rows_of(&checklist.unchecked)`
  red:    |
    ---- every_line_stands_once_in_the_section_its_box_puts_it_in
    assertion `left == right` failed
      left: [0, 2]
     right: [1]
    ---- after_a_drag_… assertion failed: note.checked_rows.is_empty()
    ---- a_run_of_ticked_… left: [{ line: 0, context: false }]
    ---- turning_the_boxes_off_… left: 2, right: 1
    test result: FAILED. 29 passed; 4 failed
```

- defect: the fixture does not carry the two keys
  how:    "uncheckedRows" and "checkedRows" deleted from the noteRead note
  red:    |
    Rust replay, cargo test -p keepclone-core --test golden_path:
    ---- the_golden_path_is_what_a_real_session_answers
    panicked: fixtures/golden-path.json is not what the core answers:
    step 7 (the editor reads the whole note back) claims { … }
    Dart decoder, fvm flutter test test/core/golden_path_test.dart:
    Null check operator used on a null value
    00:00 +0 -4: Some tests failed.
  reading: the decoder reads the key with `!`, so a missing one throws
           rather than defaulting to empty

## The keystroke number, and why the spread is not this change

`tool/measure` was taken at the branch point as well as at the end, to
answer the plan's `Order::of`-twice risk. Four readings after the change
against one before:

```yaml
before (344a02b):  phase 176us   keystroke 1003us
after, run 1:      phase 235us   keystroke 1323us
after, run 2:      phase 172us   keystroke 1278us
after, run 3:      phase 181us   keystroke 1103us
after, run 4:      phase 186us   keystroke 1008us
```

The first three were taken while the machine was still settling from the
release build; the fourth, on an idle machine, is the baseline's number.
The bridge floor — `Command::Phase`, which re-reads nothing — moves the
same way, which is what says the spread is the machine.

It also cannot be this change: `note_of` has exactly one caller,
`read_note`, so no keystroke reaches the new code. `Reply::Edited`
carries no `Note`. A per-note-read cost would show in a measurement
`tool/measure` does not take.

## Rebase onto 879bef4, 2026-09-22

Rebased by sha onto main after F115 and the two ADR commits landed:
clean. One seam: F115's `test/sync/status_fixture.dart` built a `Note`
without the two new required rows, so six sync test files did not
compile; both rows added as empty lists. Re-gate at the amended commit:
format clean, analyze clean, 704 tests green, `cairn arch check` 0 for
mobile, `cairn adr check` no findings; the Rust half re-run at 76b1545
in the executor's worktree (same core tree as the amended commit).
