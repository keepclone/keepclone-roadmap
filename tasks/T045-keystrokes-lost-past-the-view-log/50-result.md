# Result — T045

## Commit

Committed on `test/T045-a-pull-moves-the-view-by-one`, tip a556344b:

```text
98472d94 test(editor): pin that a pull moves an open note's view by one
a556344b doc(editor): say what the view log's bound counts and what it costs

         Closes T045
```

## Summary

The view log's 64 counts one entry per import (or commit) per text,
and a pass imports into an open note once, so a pull of any size moves
the view by one per text. That is now pinned at the document and at the
facade, and written where the bound is read: what an entry is, that
reaching it takes 22+ passes the shell drew none of, and that a refusal
repaints away everything typed until the next read. No behaviour
change.

## Changes

```yaml
core/crates/keepclone-document/tests/text_changes.rs:
  an_import_of_many_commits_reports_one_change_per_text — 140 commits
  (70 body, 70 title) are 140 changes where made and exactly
  [Body, Title] in the one import, each carrying all 70 inserts
core/crates/keepclone-core/tests/application_view.rs:
  one_pass_of_more_changes_than_the_log_keeps_moves_the_view_by_one —
  70 scattered remote edits, one pass: view is drawn + 1, and "!" typed
  at the drawn end against the drawn view answers Edited and lands at
  the rebased end. The 65-pass test's doc comment says passes reach the
  bound, not changes; its body is untouched
core/crates/keepclone-core/src/application/view_log.rs:
  KEPT's comment (comment lines only; KEPT stays 64)
core/doc/architecture/application-api.md:
  a paragraph after "At most 64 unseen changes": the bound counts
  imports, what reaching it takes, what a refusal costs
```

## Tests

- fmt clean; clippy --all-targets -D warnings clean;
  cargo test --no-fail-fast: 80 binaries, 1263 passed, 0 failed,
  46 ignored.
- Each new test shown red under a temporary mutation of the watch
  (one change per delta edit), reverted: see 40-log.md.
- No device step: nothing a person sees changes.

## Documentation

KEPT's comment and application-api.md's bound. mobile/doc and
document.md deliberately untouched (the plan's boundaries).

## Deviations and findings

- The document test sums inserted lengths rather than matching
  `[Insert(70)]`: Loro's delta keeps 70 adjacent `Insert(1)` items for
  the title, one change still. Loro facts the plan relied on held; no
  snapshot-mode or pending import was exercised.

## Follow-up

None.
