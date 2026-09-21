# Measure what restate() costs per writing command

# Abstract

Every writing command ends in `restate()`, which is about six reads of
the ledger, the outbox and the account, and nothing has measured what
that costs before a phone shell drives it at typing speed.

# Context

`F109` made the status a typed value the core derives, and made the core
say when the answer moved. The saying is `restate()`, and it runs after
every write:

```yaml
sync.rs:273  restate()
  account.status()                 the ledger and the cursor
  owes_edits()
  owes_uploads()
  attachments_not_on_device()
  note_ids()                       while the account is full
  device_meta
```

The doc comment calls it "a transaction per writing command", which is
the honest description and not a measurement. Today the callers are
tests. `F113` and `F114` put an editor in front of it, and an editor
writes per keystroke.

Two neighbours, deliberately not merged with this one:

```yaml
T024  one write per keystroke — the write this sits behind
T027  a projection index — the reprojection that runs beside it
```

Each is its own change with its own measurement; folding them together
would hide which one paid.

# Goal

There is a measured figure for what a writing command costs in the
status path, and a fix only if the figure asks for one.

# Acceptance Criteria

- A measured per-write figure on a release build, at 1,000 notes and at
  10,000, for a command that writes and therefore restates.
- The figure and the method are written on the page the status is
  specified on, so the next person compares rather than re-measures.
- A change is made only if the figure shows one is needed; if it does
  not, the task closes with the figure and says so.
- `cd core && cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings` and `cargo test` are clean.

# Evidence

- `F109`'s `50-result.md` — the review that raised it
- `core/crates/keepclone-core/src/application/sync.rs:267-290` —
  `restate` and its doc comment
- `core/crates/keepclone-core/src/application/status.rs` — the reads it
  derives the status from
- `T024`, `T027` — the neighbours
- `ADR-0032` — the status this path exists to answer
