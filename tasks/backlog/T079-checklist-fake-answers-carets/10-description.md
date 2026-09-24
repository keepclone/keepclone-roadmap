# Let the checklist tests' fake core answer a caret to every insert and delete, as the core does

# Abstract

The real core answers a caret to every `InsertText` (`at + len`) and
every delete (the span's start). The editor tests' fakes answer none
unless a test sets one, so every test that types and then reconciles
runs against a core that behaves unlike the device's. `B103`'s fault —
a typed character's answered caret drawn after another device's edit —
was invisible to the whole suite for that reason, and only the tests
that opt in (`_composedWond`, `answersInsertCarets`) can see its
class now.

# Context

```yaml
fakes, at 6718c10:
  mobile/test/notes/editor/note_checklist_body_test.dart:
    _Checklist.caretFor (1963), `caret: caretFor?.call(operation)`
    (2003); set by a handful of tests (211, 235, 267, 619, 1238, 1813)
  mobile/test/notes/editor/checklist_editor_test.dart:
    _Core.caretFor (469, 504), the same shape
  mobile/test/notes/editor/open_note_editor_test.dart:
    _Core.answersInsertCarets = false (1132), _caretAfter (1149-1153):
    inserts only, and off by default
the core:
  keepclone-document/src/editor/text.rs:61,69,289, editor/lines.rs,
  editor/checklist.rs:332 - the carets each operation answers
doc:
  mobile/doc/architecture/editor.md, trap "A typed character's answer
  carries a caret the row already has", last sentences: the fake
  answers no caret unless a test says so
```

Flipping the default is expected to turn some existing tests red that
never asked for a caret and would now be handed one. Each is either a
test that was passing against a core that does not exist (fix the
test) or a fault of `B103`'s class (a finding, filed rather than fixed
here). `B111` (a deciding operation's caret raced by a remote edit)
wants the same faithful fake for its tests; neither waits on the
other.

# Goal

Each editor test fake answers, by default, the caret the core answers
for the operation; a test that needs a different answer says so.

# Acceptance Criteria

- `_Checklist`, `checklist_editor_test.dart`'s `_Core` and
  `open_note_editor_test.dart`'s `_Core` answer `at + len` to an
  insert and the span's start to a delete by default, in the units the
  core counts in; the opt-in flag or override remains only as an
  override.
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
