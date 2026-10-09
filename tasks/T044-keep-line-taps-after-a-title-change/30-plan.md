# T044 plan

## Open to veto

Prepared under a lead; the maintainer was not asked. Each row is a
default taken from the code and the docs.

| # | Question | Default | Why |
| --- | --- | --- | --- |
| V1 | Narrow the rule at all, with no case seen in use? | Yes | `ADR-0043` names it as allowed; a drop names the view the drag was lifted in, so the window is as long as the finger is down; a row-start backspace is typing; the change is a few lines |
| V2 | One view token per text (title, body), or one token and a per-text check in the core? | One token. The core asks its log whether a body change stands after the named view | Each kept change already records its text. Two tokens change `Note`, `Edit` and `HoldCaret`, the bindings and every shell |
| V3 | Let a line-indexed operation through when the body changed but not the named line? | No. Any body change still refuses, as today | A line number cannot be moved without the text the shell drew. Naming the row's id instead changes the messages; see Signal |
| V4 | Which operations take the narrowed rule? | All seven: `JoinWithPrevious`, `SetHeading`, `SetChecked`, `Indent`, `Outdent`, `Drag`, `DeleteLine` | None reads the title; one rule, one match arm |
| V5 | Change the shell: replay a refused tap, or say it was lost? | No shell code changes | The shell already sends the view it drew; the core's answer is the fix. A refused tap in the body case stays a silent read, as today |
| V6 | `D044` asks for the same two sentences to be made true | Rewrite them here, true of the new rule and naming the row-start backspace; leave `D044`'s files alone | This task rewrites those exact sentences. The lead decides whether `D044` closes with this commit |
| V7 | `ADR-0043`'s "Today any unseen change refuses a line-numbered edit; a change to the title alone could be let through without breaking this rule." | Remove the sentence; reword nothing else | It states the transition, not the decision; r3 already says "a change may have moved that line" |
| V8 | Do the core's messages change? | No | Nothing on the wire changes; no binding regeneration; no rebase onto `B043` or `T043` beyond an ordinary one |

## Signal

A body change on another device still loses a tick, a drag or a
row-start backspace on a different item, which Keep does not do. Rows
already carry a stable id on the wire (`application-api.md`, "A row is
drawn by its id"); a line command naming that id instead of a line
number could never go stale. That is a message change (bindings
regenerated, rebased onto `B043` and `T043`).
Recommendation: keep it out of this task; file it as its own task with
`--milestone none` and let the maintainer place it.

## Analysis

```yaml
editor.rs:521-541 rebased:
  current view -> the operation runs untouched
  any other held view -> rebase_operation
view_log.rs:268-323 rebase_operation:
  offsets are mapped through log.after(view, field), which already
  filters the kept changes by text (view_log.rs:208-220)
  the seven line/gap operations -> Err(ViewIsStale) unconditionally
editor.rs:571-594 account_for:
  a line operation has no `written_by` (view_log.rs:364-397 -> None),
  so everything it wrote is absorbed as unseen; forget_before(view)
  drops only what the named view has seen. Unchanged by this task
```

## Implementation strategy

In `rebase_operation`, the seven line/gap operations pass through
unchanged when the log holds no body change after `view`, and are
refused as today when it does. The test is a `ViewLog` method over the
existing `after(view, TextField::Body)`. The `holds(view)` check in
`edit` (editor.rs:267) stays first: a view the log no longer reaches is
refused whatever text moved.

Rejected: a second token per text (V2); mapping a line index through
the body changes (the log holds lengths, not text, so it cannot count
the `\n`s a change inserted or deleted); naming rows by id (Signal).

## Files to modify

```yaml
core/crates/keepclone-core/src/application/view_log.rs:
  the narrowed arm, the helper, the doc comment on rebase_operation
core/crates/keepclone-core/tests/application_view.rs:
  the claims below, beside row 11's test
core/doc/architecture/application-api.md:1110-1116:
  "one indexed by a line" -> refused when the body changed since
mobile/doc/architecture/editor.md:276-283 and :1411-1419:
  the ViewOutOfDate paragraph and the drag paragraph
doc/adr/0043-an-edit-is-counted-in-the-note-the-app-showed.md:192-194:
  remove the "Today ..." sentence (V7)
```

## Phases

1. Tests first, red at the base:
   - a tick named against a view older than a title-only change is
     applied to the line it named;
   - a row-start backspace (`JoinWithPrevious`) named against such a
     view does what it does against a current view;
   - a body change refuses a line operation with `ViewOutOfDate` and
     writes nothing, whether a title change came before it or after it
     (row 11's test stays as it is);
   - after a line operation let through, a title keystroke named
     against the same old view still lands where it was typed (the log
     stays coherent).
2. The change in `view_log.rs`.
3. The four docs. Grep the tree for every other sentence that says a
   line-indexed operation is refused against any moved view, or that
   no keystroke is line-indexed, and make it true.
4. The product checks.

## Boundaries

```yaml
must not change:
  core/crates/keepclone-core/src/application/messages.rs and
  core/bindings/: no message, no regeneration (V8)
  mobile/lib/, mobile/packages/: no shell code (V5)
  ViewLog::is_current, holds, absorb, forget_before, rebase and
  map_*: the keystroke path and the bound are not this task
  editor.rs account_for and written_by: what a line op leaves in the
  log stays as it is
  the body case: any body change still refuses (V3)
  D044's task files
```

## Definition of done

Product checks:

```bash
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
```

Assumptions about the tree, to check before the first edit:

- `rebase_operation` is the only place the seven operations are refused
  for a view that is not current, and `editor.rs` `rebased` its only
  caller.
- A tick, a heading, an indent and a drag on another device write no
  text, so they add no log entry (`take_text_changes` skips a change
  that moves no offset, `document.rs:388-391`).
- `Window` in `application_view.rs` can land a title change
  (`lands([TitleInsert ..])`, as `the_title_is_rebased_through_the_
  titles_own_changes` does) and show checkboxes.
- The row-start backspace is `JoinWithPrevious` only
  (`open_note_editor.dart:1860-1861, 1900-1906`).

## Risks

- A title import that also writes a body repair adds a body entry, and
  the operation is refused as today. That is correct, not a failure of
  the fix; a test that lands a title change has to land one that moves
  only the title.
- A test that lets a line op through only because nothing landed at
  all passes at the base too. Each claim has to be red at ae32cfc7:
  the title change must be unseen when the operation is sent.
