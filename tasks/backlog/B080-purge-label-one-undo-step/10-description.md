# Purging a label takes one undo step per id on an open note

# Abstract

`purge_label` takes a label off an open note one id at a time, each its
own undo step, so on a note carrying both ids of a merged label one undo
brings the chip back and the next changes nothing visible - where `B051`
made the same removal through `RemoveLabel` one step.

# Context

```yaml
core/crates/keepclone-core/src/account/labels.rs (B051's branch):
  :125      stored notes: editor::remove_labels, one commit
  :121-129  open sessions: `for id in &carried { session.remove_label(id)
            }` - one Session::run, so one undo step, per id
core/crates/keepclone-document/src/session.rs (B051's branch):
  :418-429  Session::remove_labels - every id in one undo group
B051 50-result.md: purge's open-session loop left unchanged; V5
  flipped at review to one group for RemoveLabel
```

Core only: no message changes, no regeneration, not the runs-alone
slot. It lands after `B051`, whose helper it calls.

Open: whether undo on an open note should bring back a purged label's
ids at all, the label having no name left. Default: only the grouping
changes.

# Goal

One undo on an open note reverses a purge's change to it, whatever the
number of ids, and one redo repeats it.

# Acceptance Criteria

- The open branch of `purge_label` calls `session.remove_labels`.
- A core test through `Command`, red first: purge a merged label off an
  open note carrying both ids; one `Undo` restores both, one `Redo`
  removes both.
- `core/doc/architecture/application-api.md`'s trap on taking a label
  off covers purge's open branch.
- `cargo fmt --check`, `cargo clippy --all-targets -- -D warnings`,
  `cargo test` clean.

# Evidence

- `B051`'s `30-plan.md` V5 and `50-result.md`; the lines above
- `ADR-0018` - merged labels and their aliases
