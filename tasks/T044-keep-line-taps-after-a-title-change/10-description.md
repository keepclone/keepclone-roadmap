# Keep a tap on a line when another device only changed the title

# Abstract

Taps that act on a whole line, such as ticking a checklist item or
dragging it, are refused whenever anything changed on another device
since the screen was drawn, even when only the note's title changed. The
tap is lost without a word and the line is redrawn as it was. A
backspace at the start of a checklist row is refused the same way, so
typing can be lost too.

Example: Anna renames "Shopping" to "Groceries" on her laptop. On her
phone she is dragging "milk" to the top of the list. The rename arrives
while her finger is down, and on the drop "milk" jumps back to where it
was.

# Context

Read at ae32cfc7.

```yaml
the refusal:
  core/crates/keepclone-core/src/application/editor.rs:521-541
    rebased: an Edit naming a view that is not current goes to
    rebase_operation
  core/crates/keepclone-core/src/application/view_log.rs:108-111
    is_current: view == self.view, true only if nothing landed at all
  core/crates/keepclone-core/src/application/view_log.rs:313-319
    JoinWithPrevious, SetHeading, SetChecked, Indent, Outdent, Drag and
    DeleteLine return ViewIsStale unconditionally
the view token:
  view_log.rs:75-78, 115-126
    one counter per open note, raised once per unseen change of either
    text; each kept change records which text it moved (TextField::Body
    or ::Title, keepclone-document/src/document.rs:80-104)
  a tick, a heading and a drag write no text, so another device's tick
  or drag does not move the view; typing does
the shell, on the refusal:
  mobile/lib/notes/editor/open_note_editor.dart:1717-1725 (_checklist)
  and :1900-1906 (_joinRow; the row-start backspace is :1860-1861)
  ViewOutOfDate leads to a read and a redraw (:1405-1416); the tap is
  not sent again and nothing is said
```

A line number means nothing once the body changed unseen: the core holds
no copy of what the shell drew and cannot move an index past the change.
That is why the rule is coarse (`B041`, `ADR-0043` r3). A change to the
title cannot have moved a body line, and the log already knows which
text each change moved. `ADR-0043` names this narrowing as allowed: "a
change to the title alone could be let through without breaking this
rule".

The window is not only milliseconds. A drag names the view it was lifted
in, so a rename that arrives while the finger is down refuses the drop.

In Google Keep a tick or a drag on one device never fails because a
second device edited the title.

## Since the task was written

```yaml
B152 (done): a refused keystroke is kept and sent again where the note
  did not move. Only typed text is kept; the row-start backspace is not
  typed text, so a refused join is still read and lost.
B156 (done): the editor locks and says so when the core cannot store a
  change. It does not touch a ViewOutOfDate refusal.
F134 (done): the # picker in a checklist row. The row-start backspace
  still sends JoinWithPrevious { line }.
```

Neither shell task changed what this task fixes, and the fix stays in
the core.

Decided in preparation, open to veto in `30-plan.md`: a change to the
body still refuses every line-indexed operation, even one that did not
move the named line. Letting that through needs the command to name the
row rather than its line number, which changes the core's messages; it
is not this task.

# Goal

A line-indexed operation is refused only when the body changed since the
view it names. A change to the title alone lets it through.

# Acceptance Criteria

- A tick named against a view older than a title-only change is applied
  to the line it named.
- A backspace at a checklist row's start, named against such a view,
  does what it does against a current view.
- A body change since the named view still refuses every line-indexed
  operation with `ViewOutOfDate`, with nothing written, whatever title
  changes came with it.
- The core's code comment, the core's API page, the editor page and
  `ADR-0043` say what is refused now, and none says no keystroke can be
  refused this way.
- `cd core && cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings` and `cargo test` are clean.

# Evidence

- `B041`'s `50-result.md` Follow-up: accepted, and worth narrowing
  only if seen
- `ADR-0043`, "Why a refusal and not a guess": the narrowing named as
  allowed
- `core/crates/keepclone-core/src/application/view_log.rs:108-111`,
  `:313-319`; `editor.rs:521-541`, at ae32cfc7
- `mobile/lib/notes/editor/open_note_editor.dart:1860-1861, 1900-1906`
  at ae32cfc7: the row-start backspace is `JoinWithPrevious`
- `mobile/doc/architecture/editor.md`, the drag paragraph (V9): a drop
  names the view the drag was lifted in
