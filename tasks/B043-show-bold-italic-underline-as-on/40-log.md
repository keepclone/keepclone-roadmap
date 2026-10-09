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
