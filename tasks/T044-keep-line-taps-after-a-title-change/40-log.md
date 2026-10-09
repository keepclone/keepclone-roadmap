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
