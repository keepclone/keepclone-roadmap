# Let the editor tests' fake cores move the cursor as the real core does

# Abstract

The real core answers every typed insert and every delete with where the
cursor goes next; the editor tests' fake cores answer none unless a test
asks. So every test that types and then brings the row in line with the
core's answer runs against a core unlike the device's, which is why
B103's fault (a typed character's cursor drawn after another device's
edit) was invisible to the whole suite. Only the few tests that opt in
can see that kind of fault now.

# Context

```yaml
fakes, at 68bc4230:
  mobile/test/notes/editor/note_checklist_body_test.dart:
    _Checklist (2229): caretFor (2241), `caret: caretFor?.call(operation)`
    (2298); set by tests at 211, 235, 267, 619, 1261, 1287, 1317, 1352,
    1393, by _composedWond (1441, inserts, in UTF-16 units) and by
    _madeWithTwoRows through _Typed.caretAfter (2188, returns only)
  mobile/test/notes/editor/checklist_editor_test.dart:
    _Core (464): caretFor (492, 539), the same shape; set once (269)
  mobile/test/notes/editor/open_note_editor_test.dart:
    _Core (3221): answersInsertCarets = false (3242), _caretAfter
    (3417-3421, inserts only, `text.length` in UTF-16 units), used at
    3603; turned on by two tests (170, 196)
the core's answer (keepclone-document/src), in Unicode scalars:
  InsertText{at,text}:  at + scalars of text      editor/text.rs:56-69
  DeleteText{at,end}:   at; none for an empty span editor/text.rs:278-289
  Backspace{caret}:     caret - 1 (inside a line, or a join with the
                        checkboxes hidden); none at 0, none when it
                        takes an automatic edit back  session.rs:191-216
  DeleteForward{caret}: caret                       session.rs:223-235,
                                                    editor/lines.rs:296
  SplitLine{at}:        at + 1 while checkboxes show; a list marker
                        moves it while they are hidden editor/lines.rs:53-110
  JoinWithPrevious:     the end of the item above in the order
                                                    editor/lines.rs:222,242
  AppendItem:           the new item's start        editor/checklist.rs:361
  every other operation: none
the shell (mobile/lib/notes/editor/open_note_editor.dart):
  `_answered` (867-877) keeps an answered caret only while checkboxes
  show, and only for an operation that decides the caret (a return, a
  join, a row value with a line break, a button's operation)
doc:
  mobile/doc/architecture/editor.md, trap "A typed character's answer
  carries a caret the row already has" (1559), last sentences: the fake
  answers no caret unless a test says so
```

Flipping the default can turn existing tests red that never asked for
a caret and are now handed one. Each is either a test that was passing
against a core that does not exist (fix the test) or a fault of
`B103`'s class (a finding, filed rather than fixed here). Few are
expected: the shell drops the answered caret of a typed character, so
only a test that reads the caret after a return, a join or a pasted
line break can change. `B111` (done) gave the deciding operations a
token; its tests set their carets by hand and keep doing so.

Decided (2026-10-09, under a lead; open to veto in `30-plan.md`): the
default covers the five operations whose answer follows from their own
offsets — insert, delete, backspace, forward delete, return. A join and
an add-item still answer only what a test sets, since their caret
depends on the checklist's order, which the fakes do not keep. The rule
is written once, in the editor tests, and the three fakes use it. The
other editor fakes (`note_editor_screen_test`, `note_pictures_test`,
`note_editor_hashtag_test`, `note_purged_elsewhere_test`) run text
notes only, where the shell reads no answered caret, and stay as they
are.

# Goal

Each editor test fake answers, by default, the caret the core answers
for the operation; a test that needs a different answer says so.

# Acceptance Criteria

- `_Checklist`, `checklist_editor_test.dart`'s `_Core` and
  `open_note_editor_test.dart`'s `_Core` answer, with no test setting
  anything: `at + len` to an insert, the span's start to a delete, the
  caret less one to a backspace, the caret to a forward delete and
  `at + 1` to a return, counted in Unicode scalars as the core counts.
  The rule is written once and the three fakes use it.
- `answersInsertCarets` is gone. A test that sets a caret names only
  the operations it is about; every other operation answers the
  default.
- Every test that turned red is either corrected (it asserted
  against a caret the core never answers) or reported as a finding;
  the result lists which.
- The editor.md trap's sentence about the fake says what the fake now
  does.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `B103`'s `50-result.md`, Follow-up: "The checklist tests' fake
  (`_Checklist.caretFor`) still answers no caret by default; a
  checklist test that types and then reconciles without answering the
  insert as the core does cannot see this class of fault."
- The files and lines above
