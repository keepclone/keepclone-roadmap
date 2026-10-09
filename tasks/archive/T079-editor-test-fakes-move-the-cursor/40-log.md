# T079 log

## Assumptions, checked at 1b7450d6 (main; one commit past 68bc4230)

The commit since 68bc4230 (T062) touches only `mobile/lib/notes/list`,
its test and `notes-list.md`; no editor file.

- `caretFor` only in `note_checklist_body_test.dart` and
  `checklist_editor_test.dart`; `answersInsertCarets` and `_caretAfter`
  only in `open_note_editor_test.dart`: **held**. A grep for
  `_caretAfter` also finds `_caretAfterDeleting` in
  `open_note_editor.dart`, an unrelated shell method.
- The four V4 fakes answer `Reply.edited` with no caret, and
  `checklistOf` does not occur in their files: **held**.
- The shell reads an answered caret only in `_answered` (now 867-877),
  only while checkboxes show, only for an operation that decides the
  caret: **held**.
- The core's answers are as listed in Context: **held**, with two edges
  the rule does not model. A forward delete at a row's end with
  checkboxes shown answers none (`delete_forward`, unchanged), not the
  caret; a backspace at a line's start joins and answers the end of
  the line above, not `caret - 1`. Neither is a typed character inside
  a row, and V1 already says the rule is exact for those; the rule's
  doc names the cases with checkboxes hidden. `keepclone-core`'s
  `edited` only counts the caret into the reply: **held**.
- The trap at `editor.md` 1559-1582 is the only doc naming the fakes'
  caret: **held** (line 1553's "answers no caret" is about the real
  core's `X`).

## Plan corrections

- `_Typed.caretAfter` is removed, not kept with a fallback. It
  answered `at + 1` to a return and none to the rest, which with the
  fallback is the default exactly; the plan removes `_composedWond`'s
  override for the same reason. The three tests that use
  `_madeWithTwoRows` now run on the default (shown below).
- The two in-test overrides that answer `at + 1` to a return (the
  "return a keyboard types as text" and "row value with a line break,
  then a line added above" tests) are kept, as the plan says: the
  value is the default, but the override states what the test is
  about.
- One test added in `note_checklist_body_test.dart`: a pasted line
  break with an emoji after it. No existing test types a character
  outside the BMP and then reads the answered caret, so nothing showed
  the scalar count the criterion asks for. Of all the edits a row
  sends, only those with a line break keep their answer, and a paste
  "\n😀" is the one whose last answer is an insert's.

## Flipping the default

No test turned red. All 281 tests of the three files passed on the
first run with the default on. As the plan expected: the shell drops
the answer to a typed character, a typed deletion and a forward
delete, and every test that reads an answered caret after a return or
a join already set it by hand.

Run the other way (the rule forced to answer none, as the fakes did
before), four tests turn red: the three `a gesture on a row still
composing ... in a note made this session` tests, which now run on the
default return caret in place of `_Typed.caretAfter`, and the new
emoji test. The five `_composedWond` tests stay green either way; they
are B103's guards and go red only if the shell keeps a typed
character's caret.

- 2026-10-09 lead: executor tip 029345d2 over 1b7450d6; rebased onto 3d04d23a (main after F134) with no conflict, tip c2624c3e. Reviewed at c2624c3e.

- 2026-10-09 lead, review round 1: exit back and signal, 1 blocking finding (editor.md trap claims every editor fake answers the caret; four do not), 1 non-blocking (answered_caret.dart does not name the forward-delete case at a row end). The signal: "V4's premise no longer holds since F134 landed: note_editor_hashtag_test.dart now runs checklists and its fake answers no caret". Lead's judgment: no decision for the maintainer; the Boundary kept T079 out of that file only to avoid a conflict with F134, which has landed, so T079 extends to that fake (V4 amended), no RFC. The reviewer could not run one probe: the harness refused its edit of mobile/lib for a mutation.

## Review round 1

- **Blocking, the trap sentence claims every editor fake answers the
  caret.** Fixed: `editor.md` now names the four fakes that run
  checklists and says the text-note fakes answer none, since the shell
  reads none there. `open_note_editor_test` counts among the four: it
  runs checklists (`_Core.checklist`).
- **Non-blocking, the forward delete at a row's end.** Fixed:
  `answered_caret.dart`'s doc names it, with the reason it does not
  matter (a forward delete never decides the caret).
- **Extension (the lead's decision), the hashtag fake.**
  `note_editor_hashtag_test.dart`'s `_Account` takes `caretFor =
  answeredCaret`, additions only. V4 and the Boundaries in `30-plan.md`
  amended. No test there turned red (24 of 24). Forcing the rule to
  answer none leaves them green too: no test there yet reads an
  answered caret, so the rule guards the next one that does.

- 2026-10-09 lead, review round 2: exit accept, 0 blocking findings, 1 nit (in the result under Noticed), no RFC; the reviewer ran every probe itself. Tip 42c76bb0, two commits over 3d04d23a (main); accepted.
