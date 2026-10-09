# Log — B043

## Preparation

- The fork in the meta (a field on the edit's answer, or a command of
  its own) closed on reading, not on taste: the core never learns the
  selection on the edit path. `Operation::CaretMoved` carries no
  position, and a remote edit reaches the screen as a `Note` read with
  no edit answer. A field would have needed `CaretMoved` changed too,
  and would still have missed the remote case.
- `Session::mark_is_on` already exists with the exact rule the
  description asks for, so the core work is reaching it, not writing it.
- The acceptance criterion "without a second round trip per keystroke"
  was replaced: a read command costs one message per ask. It is now
  bounded by asking only while the strip is shown (V5), and typing never
  waits for it.
- Two criteria that said how to prove or build it (a widget test, a
  `_Character` flag) moved to the plan as S1 and V9.

## Execution

Branch `fix/B043-show-bold-italic-underline-as-on`, cut from ae32cfc7
in the agent2 slot; tip `b15c8a59`. The lead ran `roady task start` and runs `roady
task review`; this session commits the worked repository only.

Assumptions under *Definition of done*, checked before the first edit:

- `mark_is_on` has no caller outside `keepclone-document`: held (grep
  finds `session.rs` and the crate's own tests only).
- `HoldCaret` routed only at `application.rs:209`, no phase or
  lifecycle entry needed: held. `MarksOn` is routed beside it, and the
  no-account and signed-out tests in `tests/session.rs`, which send
  every account command, pass with it added to their list.
- `messages.rs` is in the generator's `rust_input`: held. The
  regeneration wrote `Command_MarksOn` and `Reply_MarksOn`; `api.rs`
  is untouched.
- `_holdCaret` at 682, 780, 1241, 1269, 1681, 1792, 1836, 1902 and
  `_formatting` written at 205, 292, 339, 374, 893, 912: held, line
  for line.
- `FakeCoreClient` answers an unscripted command `Done`: held. Existing
  strip tests get `CoreAnsweredOtherwise` for the ask, which V7 draws
  off and logs once; none of them failed.

Where the work left the plan's forecast:

- `view_log::over` (a mark range's two ends, mapped opposite ways) is
  now `pub(super)`, so the ask reads a range exactly as `ToggleMark`'s
  rebase reads it rather than restating the rule.
- `tests/session.rs` gained `MarksOn` in its list of account commands.
- The ask is the first line of `_holdCaret` rather than a call beside
  each of its eight callers: V5's list is that function's callers, and
  one call cannot miss a new one. `_styled` asks after its refresh,
  which holds no caret.
- `_formatting` in the screen became a getter and setter over one
  field, so the six writes tell the editor without each being touched.
- The shell tests went into a new `test/notes/editor/marks_on_test.dart`
  with its own answering closure over the shared `FakeCoreClient` and
  `WithholdingCore`, rather than into the 3,600-line
  `open_note_editor_test.dart`.
- "Advance the view" in the Boundaries: the handler absorbs what the
  note took in unseen before it reads, as `HoldCaret` and every editor
  command do. That moves the core's held view only by changes another
  device made, exactly as the next command would; the ask itself adds
  nothing to the log. C3 checks the view a read answers is the same
  before and after an ask.
- A fake in the first run of the new tests answered `ResolveCaret` with
  `Done`; the reconcile threw `CoreAnsweredOtherwise` and locked the
  editor, which the remote-edit test caught as a missing second ask.
  The fake now refuses it as a spent token.

- 2026-10-09 lead: rebased onto 464892b1 (main after T039) with no conflict; the tip is now 6cd0ae05 (the same change as b15c8a59). Review round 1 starts at 6cd0ae05; a second rebase onto B044's landing is expected, since both change the editor screen.

## Review round 1

Reviewer at 6cd0ae05 (base 464892b1). Exit: back, for one finding.

```yaml
R1-1:
  what: >
    `asking_which_marks_are_on_changes_nothing`
    (core/crates/keepclone-core/tests/application_editor.rs:1224-1245)
    compares a part of the state, `(view, can_undo)`, not the whole.
    It cannot see the ask hold an anchor, raise an event or end the
    typing step (the test sends CaretMoved before the press, so a
    typing step the ask ended looks the same). The code is right; the
    test does not prove the Boundaries' "the ask writes nothing".
  shown_by: >
    Mutation: in `marks_on`, after the offsets are read, hold an anchor
    (`self.editors.hold(note_id, self.account.note_anchor(..))`).
    `cargo test -p keepclone-core --test application_editor`: all 79 of
    the task's tests pass. A scratch test catches it: hold a caret,
    read the note, send MarksOn through `send_as`, read again, hold
    again; assert `after == before` (the whole Note), no events, and
    the second anchor id is the first + 1. Fails: `left: <first + 2>`.
    A second scratch test (type "oa", ask twice, type "t", one Undo
    leaves "") passes on the change and fails when the ask runs
    CaretMoved; its control (a real CaretMoved between) leaves "oa".
  asked: >
    Make the C3 test compare the whole Note, the events the ask raised,
    the next anchor id, and the typing step (or add a test beside it
    for the step). Show it failing under the anchor mutation.
blocks: yes (the brief asks the whole state compared)

noticed (no change asked):
  - 50-result.md says removing the strip-shown check fails 7 shell
    tests. Rerun: 6 fail in marks_on_test.dart, 9 across
    test/notes/editor (3 more in open_note_editor_test.dart and
    note_pictures_test.dart, which count log lines or commands).
```

- 2026-10-09 lead: review round 1 at 6cd0ae05, exit back, 1 blocking finding (C3 `asking_which_marks_are_on_changes_nothing` compares only view and can_undo; an ask that holds an anchor passes all 79 tests), 1 nit (the strip-shown mutation count), no RFC; the reviewer ran every probe itself. Reviewed in slot agent2 detached at the tip.

### Answer to round 1

On the lead's rebase (6cd0ae05, base 464892b1), amended into the one
commit; tip `90313a40`.

- R1-1: changed. `asking_which_marks_are_on_changes_nothing` now holds
  a caret before the ask and another after it, sends the ask through
  `send_as`, and asserts the whole `Note` is equal before and after, no
  event was raised, and the second token is the first + 1. Beside it,
  `an_ask_between_two_keystrokes_leaves_them_one_undo_step`: `oa`, ask,
  `t`, one undo leaves ""; the control with a `CaretMoved` between
  leaves `oa`. Mutations, each reverted: an ask that holds an anchor
  fails the C3 test (79 passed, 1 failed); an ask that runs
  `CaretMoved` fails both new assertions' tests and the two press
  tests (76 passed, 4 failed). The typing-step test passes under the
  anchor mutation, since an anchor does not end the step; C3 is the
  one that sees it.
- Nit: the result now gives the reviewer's count, 6 in
  `marks_on_test.dart` and 9 across `test/notes/editor`.
- No regeneration: only a test changed; the hash check matched.
- Rebased 90313a40 onto 97c45d62 (after T044 and B044) with no
  conflict; tip `1080c0f9`. Every check reran green there, and the
  hash check matched with no regeneration.

## Review round 2

Reviewer at 1080c0f9 (base 97c45d62). Exit: accept.

```yaml
diff_scope: >
  git range-diff 464892b1..6cd0ae05 97c45d62..1080c0f9 differs only in
  tests/application_editor.rs: C3 rewritten, the helper
  `undone_after_typing_around` and the test
  `an_ask_between_two_keystrokes_leaves_them_one_undo_step` added.
  No other file differs from round 1.
R1-1: closed.
  ask holds an anchor: application_editor 79 passed, 1 failed
    (asking_which_marks_are_on_changes_nothing)
  ask runs CaretMoved: 76 passed, 4 failed (both press tests, C3,
    an_ask_between_two_keystrokes_leaves_them_one_undo_step)
  both reverted
merged editor: >
  open_note_editor.dart after B044: the edits are still sent before the
  ask in _bodyReported (701, 703), _rowReported (1904, 1909) and
  _caretMoved (800-801); _askMarksOn is still unawaited; the screen
  writes _formatting only through its setter (221-222, 309, 356, 391,
  947, 966).
checks: >
  cargo fmt --check clean; clippy -D warnings clean; cargo test
  --no-fail-fast 1747 passed, 0 failed, 57 ignored; dart format 0
  changed; flutter analyze no issues; flutter test 2072 passed; binding
  package 19 passed; cairn arch check no findings.
```

- 2026-10-09 lead: review round 2 at 1080c0f9 (rebased onto 97c45d62 over B044, no conflict), exit accept, 0 findings, no RFC; the reviewer ran every probe itself. Reviewed in slot agent2 detached at the tip. Accepted at 1080c0f9; main at 97c45d62. The device hand check (typing lag with the strip open) is the maintainer's, in the result.
