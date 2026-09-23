# Result — B080

## Commit

```text
fix(labels): keep deleting a label for good out of an open note's undo

Purging a label took it off an open note one id at a time, each its
own undo step: undo in that note's editor then spent a press per id
bringing back ids that resolve to nothing, and wrote them back onto
the note on every device, undoing ADR-0018's strip.

The ids come off in one commit outside undo, as the session's untick
after an import does. Undo skips it; the person's own last edit stays
the next press, and neither its undo nor redo brings back an id.

Closes B080
```

## Summary

`Account::purge_label`'s open-note branch called `Session::remove_label`
per carried id, each through `run`, so one undo step each. It calls
`Session::strip_labels` once per open session instead: the typing step
ends, anything pending is committed, `editor::strip_labels` takes off
the ids the note carries without committing, and one
`commit_outside_undo` closes it when anything changed. The pending
toggle and the armed automatic edit stay, as on an import (V4).
The stored branch, `editor::remove_labels` and `Session::remove_labels`
are unchanged.

Measured: a commit outside undo folds into no open typing group, but
Loro ends the group there, so `strip_labels` ends the session's typing
step first to keep the two in step (40-log.md).

## Changes

```yaml
core/crates/keepclone-document/src/editor/text.rs:
  strip_labels(document, ids) -> Result<bool>: removes each carried id,
  no commit
core/crates/keepclone-document/src/editor.rs:  re-exports strip_labels
core/crates/keepclone-document/src/session.rs:
  Session::strip_labels(ids) -> Result<bool>: ends the typing step,
  commits, strips, commit_outside_undo when changed
core/crates/keepclone-core/src/account/labels.rs:
  purge_label's open loop: one strip_labels per session; doc comment
core/crates/keepclone-document/tests/session.rs:
  a strip over ids not carried answers false and writes nothing; a
  strip inside a typing step leaves that step one undo, no id back;
  typing on after a strip is a step of its own
core/crates/keepclone-core/tests/application.rs:
  through Command: a purge leaves an open note no undo step and no id
  to undo; an edit made before a purge is one Undo away, and neither
  that Undo nor its Redo brings back an id
core/doc/architecture/document.md:
  the one-commit rule, the sets table, the typing-step list, and the
  trap "A write the session makes on its own has to be kept out of
  undo" (the purge as its second case; binds account/labels.rs too)
core/doc/architecture/application-api.md:
  the purge paragraph says what undo does on an open note and why;
  "A list command on an open note is an undo step" no longer cites
  purge_label as working that way
```

## Tests

```yaml
cargo fmt --check:                          clean
cargo clippy --all-targets -- -D warnings:  clean
cargo test:                                 all green (896 passed, 0 failed)
diff-stat e9f2ba1 -- core/bindings mobile/packages/keepclone_core/lib/src/rust:
  nothing
red first:  tests 1-2 on the old loop; every mutation in 40-log.md red
            but 3b, an equivalent mutant (recorded there)
```

No Flutter gate: core only, no message change, nothing regenerated.

## Documentation

`document.md` and `application-api.md` as above. No ADR changes:
ADR-0018 and ADR-0039 r9 already say what this implements.

## Follow-up

None filed. The plan's Risk stands: undoing the person's own earlier
`RemoveLabel` of a label since purged puts a purged id back
(invisible; outside scope).
