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

Branch `test/T079-editor-test-fakes-move-the-cursor`, two commits over
3d04d23a (main after F134), tip 42c76bb0:

```text
test(editor): let the editor tests' fake cores answer the core's caret
test(editor): give the # picker tests' fake core the core's caret
```

## Summary

The four editor test fakes that answer a checklist's edits now answer
the caret the real core answers, by default, through one function,
`answeredCaret`: the three the criteria name, and the `#` picker
tests' fake, which runs checklists since F134 (V4, amended in review
round 1). Before, they answered none unless a test asked, so a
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
       (note_checklist_body_test.dart), in both _Core fakes
       (checklist_editor_test.dart, open_note_editor_test.dart) and in
       _Account (note_editor_hashtag_test.dart); each answers
       `caretFor(operation)`"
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
    in the three files on the first run; 24 of 24 in
    note_editor_hashtag_test.dart); nothing to correct, nothing to
    report. The hashtag tests stay green with the rule forced to answer
    none too: none of them reads an answered caret yet"
"the editor.md trap's sentence says what the fake now does":
  evidence: "'A typed character's answer carries a caret the row
    already has', last sentences: the four fakes that run checklists,
    named, answer the core's caret by default through answeredCaret; a
    test sets caretFor only for its operations; the text-note fakes
    answer none, as the shell reads none there. Before, it said the
    fake answers no caret. `grep -c checklistOf` is 0 in
    note_editor_screen_test, note_pictures_test and
    note_purged_elsewhere_test, which bears out the last clause"
"analyze and test are clean":
  evidence: "see Tests"
```

## Changes

```yaml
mobile/test/notes/editor/answered_caret.dart (new):
  answeredCaret - the core's caret for insert, delete, backspace,
  forward delete and return, in scalars; none for every other
  operation. Its doc names the core functions it copies, the cases it
  misses (a forward delete at a row's or the body's end with
  checkboxes shown; a backspace or a list return with them hidden) and
  why the shell reads none of them, and why a join and an added item
  answer none
note_checklist_body_test.dart:
  _Checklist.caretFor defaults to the rule; nine overrides end in it;
  _composedWond's override and _Typed.caretAfter removed (each equalled
  the default); one test added (pasted break, then an emoji)
checklist_editor_test.dart:
  _Core.caretFor defaults to the rule; its one override ends in it
open_note_editor_test.dart:
  _Core: answersInsertCarets and _caretAfter replaced by caretFor; the
  two tests that set the flag no longer set it (their titles hold)
note_editor_hashtag_test.dart:
  _Account.caretFor defaults to the rule and its edit answer carries
  it; additions only, no test changed
mobile/doc/architecture/editor.md:
  the trap's last sentences, as above
```

## Tests

```yaml
fvm dart format .:    0 changed
fvm flutter analyze:  No issues found!
fvm flutter test:     "+1960: All tests passed!"
cairn arch check:     no findings
```

## Documentation

Updated: the one trap sentence about the fakes in `editor.md`. Left
alone: F134's `#` picker trap in the same file; the three text-note
fakes (V4); `note_fixture.dart`, `test/support/`.

## Follow-up

None. The rule does not model a few core edges, named in its doc;
the shell reads the answer in none of them.

# Noticed
- editor.md trap, "the fake cores of the editor tests that run checklists": note_editor_colour_test.dart also runs a checklist but answers no edit at all, so it is in neither group the sentence describes (reviewer, nit; left as is).
