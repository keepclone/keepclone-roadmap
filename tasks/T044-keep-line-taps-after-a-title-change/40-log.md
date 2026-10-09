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
