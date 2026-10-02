# Correct the claim that no keystroke can be refused as out of date

# Abstract

A core comment and the editor page say only buttons send an edit
addressed by line number, so no keystroke can be refused because the
note changed underneath. In a checklist, a backspace at the start of a
row is such an edit: it is refused when the open view missed a change,
and not sent again. A developer trusting the two sentences believes
typing is never lost to that refusal; whether that backspace should
survive is T044's question, not this task's.

# Context

Found in `B152`'s preparation, 2026-09-27; read at b79caf1f.

```yaml
the untrue lines:
  core/crates/keepclone-core/src/application/view_log.rs:263-267
    rebase_operation's doc: "Only buttons are line-indexed, so no
    keystroke can meet it."
  mobile/doc/architecture/editor.md:276-280
    "... a line number computed against it cannot be rebased, and no
    keystroke is ever line-indexed."
what is true:
  mobile/lib/notes/editor/open_note_editor.dart:1699-1701, 1739-1745
    a backspace at offset 0 of a row -> _joinRow ->
    Operation.joinWithPrevious(line: row.line)
  view_log.rs: JoinWithPrevious is among the operations refused
    against a view that is not current
  B152 (done): the row-start backspace is not resent after the read
    (editor.md, the resend trap: "a backspace at a row's start ...
    keeps the read and nothing more")
```

The behaviour itself — whether that backspace should survive a change
that did not move its line — is `T044`'s (widened 2026-09-27). This
task only makes the two sentences true of the code as it stands; if
`T044` lands first and changes what is refused, the sentences follow
it instead.

# Goal

Neither the core's comment nor the editor page claims a keystroke
cannot be line-indexed; both name the row-start backspace as the one
keystroke that is, and what happens to it when refused.

# Acceptance Criteria

- `view_log.rs`'s comment on `rebase_operation` no longer says only
  buttons are line-indexed, and names the row-start backspace.
- `mobile/doc/architecture/editor.md`'s `ViewOutOfDate` paragraph no
  longer says no keystroke is line-indexed, and says a refused
  row-start backspace is read and not resent.
- `grep -rn "no keystroke is ever line-indexed" mobile/doc` and
  `grep -rn "Only buttons are line-indexed" core` find nothing.
- `cd core && cargo fmt --check` and `cargo clippy --all-targets -- -D
  warnings` are clean; lines stay within 80 columns.

# Evidence

- `core/crates/keepclone-core/src/application/view_log.rs:263-267`,
  `mobile/doc/architecture/editor.md:276-280`,
  `mobile/lib/notes/editor/open_note_editor.dart:1699-1701, 1739-1745`
  at b79caf1f
- `B152`'s preparation, 2026-09-27
