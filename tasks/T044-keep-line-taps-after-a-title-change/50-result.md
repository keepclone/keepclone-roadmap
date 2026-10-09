# T044 result

Branch `fix/T044-keep-line-taps-after-a-title-change`, cut from
464892b1; tip c9c78988 (one commit).

## Commit

Committed by this session, under the lead's permission:

```text
fix(editor): keep a tap on a line when another device only renamed

A tick, a heading, an indent, a drag, a delete-line and the backspace
at a checklist row's start were refused as out of date whenever
anything changed on another device since the screen was drawn, even a
rename. The tap was lost without a word. A title change cannot move a
body line, and the core already knows which text each unseen change
moved, so a line operation is now refused only when the body changed
since the view it names.

Closes T044
```

## Summary

`rebase_operation` (`view_log.rs`) refused the seven line and gap
operations for any view that was not current. It now lets them through
untouched when the log holds no body change after the named view, and
refuses them as before when it does. The test is a new private
`ViewLog::body_changed_after`, over the existing `after(view, Body)`.
`holds`, `is_current`, `absorb`, `forget_before`, `rebase`, the
`map_*` methods, `account_for` and `written_by` are unchanged. No
message, binding or shell code changed (V5, V8). The docs and
`ADR-0043` now say what is refused.

## Acceptance Criteria

- **A tick against a view older than a title-only change lands on its
  line.** `a_tick_against_a_view_older_than_a_title_change_lands_on_its_line`
  ticks row 1 against the view before a rename and reads
  `[false, true]`. At 464892b1 it fails: `Refused { ViewOutOfDate {
  view: 0, held: 1 } }`.
- **A row-start backspace against such a view does what it does against
  a current view.** `a_row_start_backspace_against_a_view_older_than_a_title_change_joins`
  compares the body with the same join sent against a current view
  (`MilkNext` both). Fails at the base with the same refusal.
  `every_line_operation_passes_a_change_to_the_title_alone` covers all
  seven operations (V4); it fails at the base on `JoinWithPrevious`.
- **A body change still refuses every line operation, nothing written,
  whatever title changes came with it.**
  `a_body_change_refuses_every_line_operation_whatever_the_title_did`
  lands a rename before and after a body insert, sends each of the
  seven against the old view, checks `ViewOutOfDate` naming that view,
  and compares the whole `Note` before and after. It passes at the base,
  as it must; with the new guard disabled by hand it fails, as does row
  11's `a_line_indexed_operation_against_a_moved_view_is_refused_by_name`
  (`Edited` where a refusal was expected). The log stays coherent after
  a let-through operation:
  `a_title_keystroke_after_a_line_operation_let_through_lands_as_typed`
  (`The Shop!` after a join against the pre-rename view; fails at the
  base because the join is refused). Only a body change the view has
  not seen refuses:
  `a_tick_after_a_redrawn_body_change_and_a_rename_lands_on_its_line`
  ticks against a view read after a remote body change, with a rename
  unseen on top; it fails if `body_changed_after` counts every kept
  body entry, seen or not (`ViewOutOfDate { view: 1, held: 2 }`).
- **The code comment, the API page, the editor page and `ADR-0043` say
  what is refused now; none says no keystroke can be refused this
  way.** `grep -rn "no keystroke is ever line-indexed\|Only buttons are
  line-indexed"` over `core`, `mobile/doc`, `doc` finds nothing (at the
  base it finds `view_log.rs:266` and `editor.md:283`). The comment and
  both pages name the row-start backspace; `ADR-0043` lost its status
  sentence (below).
- **fmt, clippy, test clean.** See Tests.

## Changes

```yaml
core/crates/keepclone-core/src/application/view_log.rs:
  ViewLog::body_changed_after; the seven line operations refused only
  when it answers true; rebase_operation's doc comment
core/crates/keepclone-core/tests/application_view.rs:
  six tests beside row 11's, and the helpers every_line_operation and
  renamed
core/doc/architecture/application-api.md:
  "An offset is counted in the view the operation names": a line or gap
  operation is refused when the body changed; a title change lets it
  through; the row-start backspace is such an operation
mobile/doc/architecture/editor.md:
  the ViewOutOfDate paragraph (names the row-start backspace, says it is
  read and not resent, and that a title change lets it through) and the
  drag paragraph (a body change refuses a drop; a rename does not)
doc/adr/0043-an-edit-is-counted-in-the-note-the-app-showed.md:
  removed the sentence "Today any unseen change refuses a line-numbered
  edit; a change to the title alone could be let through without
  breaking this rule." (V7). Nothing else reworded; r3, binds and the
  index are unchanged
```

## Tests

```yaml
cd core && cargo fmt --check:                           clean
cd core && cargo clippy --all-targets -- -D warnings:   clean
cd core && cargo test --no-fail-fast:  1736 passed, 0 failed, 57 ignored
  application_view:  77 passed (71 before, 6 added)
at the base, application_view with the first five new tests:  4 fail
  (the body-case test passes there by design; see above)
the redrawn-body test:  not run at the base; what it pins is shown by
  the reviewer's mutation, under which it fails
```

`cairn arch check` and `cairn adr check`: no findings. Nothing run on a
device; the plan names no by-hand check.

## Documentation

Updated as under Changes. Left alone: `editor.md`'s join paragraph
("any line-indexed operation in that window is refused"), true still
because a join writes the body; D044's task files (V6). D044's two
sentences are now true of the new rule; whether D044 closes with this
commit is the lead's call.

## Steps the lead took over

`roady task start`, `roady task review` and the store commit are the
lead's. The worked repository's commit is this session's, on the lead's
permission.

## Follow-up

- The preparer's signal (a body change on another device still loses a
  tick, a drag or a row-start backspace on another row; naming the row
  by id would fix it and changes the messages) is filed by the lead.

## Noticed

- Nothing new beyond the preparer's two items, which the lead files.
- `messages.rs:845-847`: the `ViewOutOfDate` comment still lists a line
  or gap index with no body condition; changing it regenerates the
  binding (V8), so it is handed to B222.
- `messages.rs:492` says `line` and `gap` are counts of Unicode scalar
  values; they are a line index and a gap index. A nit, not changed
  here.
