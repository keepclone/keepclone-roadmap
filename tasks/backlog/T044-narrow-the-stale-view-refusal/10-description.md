# Do not lose a tap to a change that moved no line

# Abstract

Every line-indexed operation is refused whenever anything at all landed
since the view the shell drew, so a tick or a drag is lost to another
device having changed only the note's title.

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
