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
