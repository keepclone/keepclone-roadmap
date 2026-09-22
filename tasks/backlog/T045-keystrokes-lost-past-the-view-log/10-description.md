# Do not drop the keystrokes in flight when the view log has moved on

# Abstract

The view log keeps 64 entries, so a burst past that during an open
composition refuses the edit outright and the shell repaints from the
note: the characters in flight are neither applied nor resent.

# Context

```yaml
core/crates/keepclone-core/src/application/view_log.rs:26
  const KEPT: usize = 64
core/crates/keepclone-core/src/application/view_log.rs:80-91
  absorb pops the front once the log is longer
core/crates/keepclone-core/src/application/view_log.rs:69-71
  holds(view) is false once the log has pruned past it
core/crates/keepclone-core/src/application/editor.rs:140,150
  both routes answer Failure::ViewOutOfDate
```

The refusal is the right shape — "nothing written and no retry: the
shell reads the note again" — and it is what keeps an offset from being
applied against text nobody drew. What it costs is the word the person
was in the middle of: the mobile shell answers `ViewOutOfDate` with a
reconcile, which repaints the field from the core, and the keystrokes
that had not yet been accepted are gone.

Sixty-four unseen changes is a lot; a pull landing a device's whole
backlog under an open editor is where it happens. Nothing has counted
how often that is, which is the first half of this task.

# Goal

A burst of remote changes under an open editor does not silently eat
what the person was typing.

# Acceptance Criteria

- It is counted, not guessed: a test drives a realistic burst under an
  open editor and records how often the log prunes past the drawn view.
- Whatever is decided — a larger bound, holding the composition, or
  accepting the loss — is written where the next reader looks: the
  bound's own comment and `core/doc/architecture/document.md`.
- If the behaviour changes, a test pins what happens to an edit that
  arrives after the prune.
- `cd core && cargo test` is clean.

# Evidence

- `B041`'s `50-result.md` Follow-up — more than 64 unseen changes
  mid-composition loses the in-flight keystrokes
- `core/crates/keepclone-core/src/application/view_log.rs:26`, `:69-91`
- `core/crates/keepclone-core/src/application/editor.rs:140`, `:150`
- `mobile/lib/notes/editor/open_note_editor.dart` — the reconcile that
  answers the refusal
