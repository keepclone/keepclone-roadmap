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

## Review, 2026-10-09

Fresh reviewer, in the agent3 slot detached at 1bb40bfd; base 464892b1.
Exit: accept. Two findings, neither blocks.

```yaml
checks at the tip:
  cargo fmt --check:                         clean
  cargo clippy --all-targets -D warnings:    clean
  cargo test --no-fail-fast:   1735 passed, 0 failed, 57 ignored
  cairn arch check / cairn adr check:        no findings
  added lines over 80 columns:               none
base view_log.rs with the new tests:
  4 of 5 fail, each Refused { ViewOutOfDate { view: 0, held: 1 } }
  (the title-keystroke test on "Milk\nNext" != "MilkNext");
  the body-case test passes, by design
mutations (application_view):
  guard disabled (if false && ...):  body-case test and row 11's fail
                                     (Edited where a refusal was due)
  body_changed_after also counts the title:  the 4 title-only tests fail
  body_changed_after counts every kept body entry, seen or not:
    survives the whole keepclone-core suite (finding 1)
paper:
  one view counter per note; every absorbed TextChange raises it
  a body change = a kept Body entry after the named view: remote text,
    a session repair, or what an own line op or automatic edit wrote;
    marks and ticks add none (B223, known)
  after() skips what the view saw and then filters by field, so a body
    entry refuses whatever title entries stand before or after it
  lines.rs and checklist.rs never read or write the title, so an
    operation let through cannot address anything a rename moved
```

- Finding 1, not blocking: no test pins that a body change the named
  view already saw does not refuse. Reachable: a remote body change, the
  shell reads and redraws (entries stay until the next edit's
  `forget_before`), a rename lands, a tick against the redrawn view. A
  scratch test doing that (land `insert(9, "!")`, read the view, land
  `renamed()`, `SetChecked { line: 1 }` against the read view) passes
  at the tip and fails under the third mutant with `ViewOutOfDate {
  view: 1, held: 2 }`. One test would pin it; the code is right.
- Finding 2, not blocking: `messages.rs:845-847` (`Failure::
  ViewOutOfDate`, copied into the generated `messages.dart`) still lists
  "a line or gap index" among the cases with no body condition. Fixing
  it regenerates the bindings, which V8 rules out; it fits B222, which
  changes the messages anyway.

## Review round 1

- Finding 1: fixed. Added
  `a_tick_after_a_redrawn_body_change_and_a_rename_lands_on_its_line`,
  the reviewer's sequence. It passes at the tip and fails under the
  reviewer's third mutation (`body_changed_after` counting every kept
  body entry) with `ViewOutOfDate { view: 1, held: 2 }`; the mutation
  was put back.
- Finding 2: not changed here (V8); named under Noticed for B222.
- The test was folded into the task's commit with `--amend`, so a
  footer scan finds one `Closes T044`. New tip c9c78988, replacing
  1bb40bfd.
- ADR-0043: one sentence removed, the sentence before it only rewrapped.
- D044's four criteria hold at 1bb40bfd.

- 2026-10-09 lead: review round 1 at 1bb40bfd, exit accept with 2 non-blocking findings, no RFC; the reviewer ran every probe itself. The lead sends it back for one round anyway: finding 1 (no test pins that a body change the named view already saw lets a line operation through; the reviewer's mutation survived the suite) is small, in code the task touches and inside its Boundaries, so it is fixed in the task. Finding 2 (messages.rs:845-847 still lists a line or gap index among ViewOutOfDate's refusals with no body condition; fixing it regenerates the binding, which V8 forbids) goes to B222, which changes the messages anyway.

## Review round 2, 2026-10-09

Reviewer, in the agent3 slot detached at c9c78988; base 464892b1.
Exit: accept.

```yaml
diff 1bb40bfd..c9c78988:  tests/application_view.rs only, +26 lines,
                          the one new test; commit message unchanged
finding 1 re-run:  body_changed_after counting every kept body entry
  -> a_tick_after_a_redrawn_body_change_and_a_rename_lands_on_its_line
     FAILED, Refused { ViewOutOfDate { view: 1, held: 2 } }; 76 others
     pass; mutation reverted
cargo fmt --check:                          clean
cargo clippy --all-targets -D warnings:     clean
cargo test --no-fail-fast:  1736 passed, 0 failed, 57 ignored
cairn arch check:                           no findings
```

Finding 1 is closed. Finding 2 stays with B222. Note: the
executor's "Review round 1" heading was inserted above the last two
lines of the first review (the ADR-0043 and D044 lines), which belong
to the review, not to the answer.

- 2026-10-09 lead: review round 2 at c9c78988, exit accept, 0 findings, no RFC; the reviewer ran its own mutation. Reviewed in slot agent3 detached at the tip (both slots held core work). Accepted at c9c78988; main at 464892b1, no rebase needed. D044 closes against the same commit: the reviewer confirmed all four of its criteria hold at c9c78988.
