# T044 log

## Preparation, 2026-10-09

- Prepared under a lead at ae32cfc7; every default is in the plan's
  veto table. The maintainer was not asked.
- The view token is one counter, but each kept change already records
  which text it moved, so the narrowing needs no message change.
- Mapping a line number through a body change was looked at and
  dropped: the log keeps lengths, not text, so it cannot count the
  `\n`s a change inserted or deleted.
- B152, B156 and F134 did not touch the refused tap or the row-start
  backspace; the scope did not shrink.

- 2026-10-09 lead: readied. V1 to V8 are the lead's decisions, open to veto; V7 removes a status sentence ("Today any unseen change refuses...") from ADR-0043, which the maintainer's rule allows (an ADR records the target, not the transition) and is for them to see at the accept. The preparer's signal (a body change on another device still loses a tick, a drag or a row-start backspace, which Keep does not do; the fix names a row by its id and changes the messages) is filed as its own task with no milestone, not an RFC: it is a placement question for the board, and T044 stands either way.

## Execution, 2026-10-09

Under a lead, in the agent3 slot, on
`fix/T044-keep-line-taps-after-a-title-change` cut from 464892b1. The
lead took over `roady task start`, `roady task review` and the store
commit; this session commits the worked repository.

Assumptions from the plan, checked at 464892b1:

- `rebase_operation` is the only place the seven operations are refused
  for a view that is not current, `editor.rs` `rebased` its only caller:
  held (grep for `rebase_operation` and `ViewIsStale` in
  `keepclone-core/src`).
- A tick, a heading, an indent and a drag write no text, so they add no
  log entry: held. `loro/document.rs` `watch` drops a change that fails
  `TextChange::moves_an_offset`, and the API page says a checked flag
  does not advance the view.
- `Window` can land a title change and show checkboxes: held; the new
  tests use `checklist()` and `lands([TitleInsert ..])`.
- The row-start backspace is `JoinWithPrevious` only: held
  (`open_note_editor.dart:1903`, the one `joinWithPrevious` in
  `mobile/lib`). Every other line operation the shell sends comes from
  a button or a gesture.

- The body-case test (`a_body_change_refuses_every_line_operation_
  whatever_the_title_did`) passes at the base, as it must: it pins what
  does not change. To show it can fail, the guard was disabled by hand
  (`if false && ...`) and the view tests run: it and row 11's test
  failed with `Edited` where `ViewOutOfDate` was expected. The guard was
  put back.
- `mobile/doc/architecture/editor.md`'s join paragraph ("any
  line-indexed operation in that window is refused") was left as it is:
  a join writes the body, so it stays true.
- Committed as 1bb40bfd, the branch tip.
