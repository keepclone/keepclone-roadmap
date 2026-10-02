# Keep a tap on a line when another device only changed the title

# Abstract

Taps that act on a whole line, such as ticking a checklist item or
dragging it, are refused whenever anything changed on another device
since the screen was drawn, even when only the note's title changed. The
tap is lost without a word and the line is redrawn as it was. A
backspace at the start of a checklist row is refused the same way, so
typing can be lost too.

# Context

```yaml
core/crates/keepclone-core/src/application/editor.rs:343-358
  rebased: Editing::Document(op) if !log.is_current(view) -> rebase
core/crates/keepclone-core/src/application/view_log.rs:74-76
  is_current is view == self.view - true only if nothing landed at all
core/crates/keepclone-core/src/application/view_log.rs:262-267
  JoinWithPrevious, SetHeading, SetChecked, Indent, Outdent, Drag and
  DeleteLine return ViewIsStale unconditionally
```

A line number means nothing once an unseen change landed, because the
core holds no copy of what the shell drew and cannot rebase an index
against it. That is why the rule is coarse, and `B041` took it
deliberately.

A title-only change cannot have moved a body line, and the log knows
which it was. The cost of the coarse rule is one lost tap in the window
right after another device renamed the note — the shell re-reads and
the tap is not replayed, because deciding that the tap still means the
same row is a rule the shell may not hold.

`B041`'s result records this as accepted and worth narrowing "only if it
is ever seen".

## Widened, 2026-09-27: a keystroke meets the refusal too

Found in `B152`'s preparation, 2026-09-27. The premise above — only
buttons are line-indexed, so only a tap is lost — does not hold. In
checklist mode a backspace at a row's start is a keystroke, and it is
sent as `JoinWithPrevious { line }`:

```yaml
at b79caf1f:
  mobile/lib/notes/editor/open_note_editor.dart:1699-1701
    backspace with the caret at offset 0 of a row -> _joinRow(row)
  :1739-1745 _joinRow: holds the caret, sends
    Operation.joinWithPrevious(line: row.line), draws nothing ahead
  core/crates/keepclone-core/src/application/view_log.rs:263-267
    JoinWithPrevious is refused ViewIsStale against any view that is
    not current, "Only buttons are line-indexed, so no keystroke can
    meet it" - untrue (D044)
  B152 (done): typing refused for its view is resent where the note did
    not move; a row-start backspace "keeps the read and nothing more"
    (mobile/doc/architecture/editor.md, the trap on the resend)
```

So the window this task names also swallows a keystroke: another
device's change lands, the person backspaces at a row's start, and the
join (or the outdent, on an indented row) silently does not happen; the
read redraws the row as it was. Narrowing to body changes closes it
for a title change only; a body change elsewhere in the note still
refuses the join, and whether that deserves more than the read (a
resend where the named line provably did not move, as `B152` does for
typing) is a question this widening adds, not an answer.

The docs that say no keystroke can meet the refusal are `D044`'s.

# Goal

A line-indexed operation is refused only when a change could actually
have moved the line it names.

# Acceptance Criteria

- The refusal distinguishes a change that touched the body from one
  that did not, and lets the operation through in the second case.
- A core test lands a title-only change under an open editor and
  asserts the tick that follows is applied rather than refused.
- The body case is unchanged: a body edit still refuses every
  line-indexed operation, with the existing failure.
- `cd core && cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings` and `cargo test` are clean.

# Evidence

- `B041`'s `50-result.md` Follow-up — accepted, and worth narrowing
  only if seen
- `core/crates/keepclone-core/src/application/editor.rs:343-358`
- `core/crates/keepclone-core/src/application/view_log.rs:74-76`,
  `:262-267`
- `F114` — checklist mode is entirely line-indexed operations, which is
  what makes the window matter
- `mobile/lib/notes/editor/open_note_editor.dart:1699-1701, 1739-1745`
  at b79caf1f — the row-start backspace is `JoinWithPrevious`
  (`B152`'s preparation, 2026-09-27)
