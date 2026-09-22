# Log: B065

## Forks

The lead relayed the plan's three forks as recommended: the record
moves (A), as A1 in `editor.rs`, and `in_view` stays at `at`.

## Branch

Cut from `main` at d14fa4f during preparation; `main` moved to aee658b
(F118, Dart only) before execution and the branch was rebased onto it.
The four tests written in preparation rode along as a commit, folded
into the one change at the end: 1bd19f8.

## Baseline

Before the first edit, `cargo test` on the rebased branch: every suite
green except `application_view`, 37 passed and the four new tests
failing as the plan records ("Milk\n\nyNext", "Milkx\n\nyNext",
"Milk\n\nZyNext", view 1 for 0). The boundary line
(`keepclone-document`, `messages.rs`, `view_log.rs` against `main`)
was empty.

## During

- `written_by` is left pure, as the boundary says; the second spelling
  is built in `Editing::written`, where the operation is already in
  document coordinates, and only `matches` reads it. `in_view` is
  built by the same function and never reads `also`.
- The live editor tests ran against the machine-wide stack on :8080.

## Mobile trap

F114 is not on `main`, so the trap "A return at an item's end is not
counted as the shell's own" in `mobile/doc/architecture/editor.md`
stays on F114's branch; removing it is F114's rebase step.

## Review

- Added a fifth test at review, `a_return_at_an_items_end_leaves_the_items_new_text_on_it` (remote `Q` at the item's end: `MilkQ` / `y` / `Next`). It is green. Moving `written_by`'s `SplitLine` record to `at + 1` temporarily left it green and turned only `..._leaves_the_next_items_new_text_on_it` red, so the fourth test pins the view record, not this one.
- Wording: the comment and the result now say the second spelling is offered for every return unconditionally, and why that is safe; the doc link text matches `document.md`'s heading "Where the new line is placed while checkboxes show".
