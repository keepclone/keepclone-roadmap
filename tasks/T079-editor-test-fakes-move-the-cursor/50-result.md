# T079 result

## Under a lead

The lead's brief took over three steps of `task-execute`:

- **Status changes.** The lead ran `roady task start T079`; this
  execution ran no `roady task` command (no `review`) and committed
  nothing in the store. The lead commits this file and the log.
- **Commit.** Committed on `test/T079-editor-test-fakes-move-the-cursor`
  with the lead's permission, in the project's format; no message is
  proposed here, nothing pushed.
- **Escalation.** A shell fault found by a red test (V7) would go to
  the lead to file. None was found.

## Commit

```text
test(editor): let the editor tests' fake cores answer the core's caret
```

## Summary

The three editor test fakes that answer a checklist's edits now answer
the caret the real core answers, by default, through one function,
`answeredCaret`. Before, they answered none unless a test asked, so a
test that typed and then reconciled ran against a core unlike the
device's (B103's fault was invisible). A test that needs a different
answer names its operations and falls back to the rule for the rest.
No existing test turned red; one test was added to show the scalar
count.

## Acceptance Criteria

```yaml
"the three fakes answer the five operations by default, in scalars, one rule":
  evidence:
    - "`caretFor = answeredCaret` is the field's default in _Checklist
       (note_checklist_body_test.dart), and in both _Core fakes
       (checklist_editor_test.dart, open_note_editor_test.dart); each
       answers `caretFor(operation)`"
    - "the rule forced to answer none (the old fakes): 4 tests of the
       three files turn red - the three 'a gesture on a row still
       composing ... in a note made this session' tests, which run on
       the default return caret now, and the new emoji test. With the
       rule: all pass"
    - "the rule counting `text.length` (UTF-16) in place of
       `text.runes.length`: the new test 'a pasted line break and an
       emoji after it: the new row has the caret after the emoji' fails,
       `Expected: true / Actual: <false>` on the new row's focus - the
       caret lands in `eggs`. With scalars: passes"
    - "`git grep 'answersInsertCarets\\|at + text.length' -- mobile/test`:
       6 lines at 1b7450d6, 0 on the branch"
"answersInsertCarets is gone; an override names only its operations":
  evidence:
    - "the grep above"
    - "`git grep -A2 'caretFor = (' -- mobile/test` has no override
       answering null; every one ends in `answeredCaret(operation)`"
"every red test corrected or reported":
  evidence: "none turned red when the default was flipped (281 of 281
    in the three files on the first run); nothing to correct, nothing
    to report"
"the editor.md trap's sentence says what the fake now does":
  evidence: "'A typed character's answer carries a caret the row
    already has', last sentences: the fakes answer the core's caret by
    default through answeredCaret; a test sets caretFor only for its
    operations. Before, it said the fake answers no caret"
"analyze and test are clean":
  evidence: "see Tests"
```

## Changes

```yaml
mobile/test/notes/editor/answered_caret.dart (new):
  answeredCaret - the core's caret for insert, delete, backspace,
  forward delete and return, in scalars; none for every other
  operation. Its doc names the core functions it copies, where it is
  exact (checkboxes shown) and why a join and an added item answer none
note_checklist_body_test.dart:
  _Checklist.caretFor defaults to the rule; nine overrides end in it;
  _composedWond's override and _Typed.caretAfter removed (each equalled
  the default); one test added (pasted break, then an emoji)
checklist_editor_test.dart:
  _Core.caretFor defaults to the rule; its one override ends in it
open_note_editor_test.dart:
  _Core: answersInsertCarets and _caretAfter replaced by caretFor; the
  two tests that set the flag no longer set it (their titles hold)
mobile/doc/architecture/editor.md:
  the trap's last sentences, as above
```

## Tests

```yaml
fvm dart format .:    0 changed
fvm flutter analyze:  No issues found!
fvm flutter test:     "+1952: All tests passed!"
cairn arch check:     no findings
```

## Documentation

Updated: the one trap sentence about the fakes in `editor.md`. Left
alone: F134's `#` picker trap in the same file; the four text-note
fakes (V4); `note_fixture.dart`, `test/support/`.

## Follow-up

None. The rule does not model two core edges (a forward delete at a
row's end with checkboxes shown answers none; a backspace at a line's
start answers the end of the line above); neither is sent by a typed
character inside a row, and the log names them.
