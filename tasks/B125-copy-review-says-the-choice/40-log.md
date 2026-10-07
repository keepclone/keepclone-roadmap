# Log

## Execution, 2026-10-07 (under the v2.1 lead)

- Branch `fix/B125-copy-review-says-the-choice`, cut from `e0c09c62`
  (main's tip), as the lead's brief said.
- Plan's assumption held: `copy_notice_test.dart` finds the lead and
  the alone sentences with `find.text`, never `textContaining`
  (grep over `mobile/test`), so the new line matches no existing
  finder.
- `_aloneBecause` is non-null exactly where `_compared` is null, as
  V3 said, so the slot draws `aloneBecause ?? copyReviewChoice` and
  the 8-pixel gap is now unconditional.
- A fresh worktree has no `.dart_tool`: the first `fvm dart format .`
  warned that `package:flutter_lints` did not resolve; `fvm flutter
  analyze` fetched the packages, and format was run again after it.
