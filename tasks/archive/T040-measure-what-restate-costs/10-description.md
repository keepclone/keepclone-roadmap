# Measure what restate() costs per writing command

> **Folded into T027** by the maintainer on 2026-09-26. T027's harness
> takes this measurement (restate at N = 1,000 and 10,000, nothing owed
> and one picture owed), and the acceptance criteria below that still
> matter (the figure and its method on the status page, the owed walk's
> share as its own number, `B107`'s V2 fold only if the figure asks)
> are copied into T027's. Nothing is left to do here; the status is the
> maintainer's to set. The text below is kept as the record of what
> was asked, including the reason it was once kept apart ("folding them
> together would hide which one paid"), which T027's before-and-after
> on one base answers.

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

Added 2026-09-25, from `B107`'s review: the first figure, and a walk
the list above did not have. `B107` put the notes owing a picture on
the status, and `restate` now derives it after every write:

```yaml
at f39b230:
  application/sync.rs:405-423 restate -> status_over
  application/status.rs:111-114 notes_with_pictures_owed:
    account.notes_with_owed_attachments()
  account/attachments.rs:268-289 notes_with_owed_attachments: probes
    owes_uploads first and decodes nothing while nothing is owed;
    otherwise walks Account::notes(), which reads an open note from its
    session, "its row grows with every keystroke, and this runs after
    each one"
  status.rs:121-123 attachments_not_on_device: the second walk beside it
measured (B107's review, debug build): about 4 ms a keystroke for the
  owed walk while any picture is owed
```

`B107`'s plan (V2) rejected folding the owed walk into
`attachments_not_on_device`'s walk to keep `B109`'s code intact, and
left that fold to this task if the figure asks for it: it halves the
walks while a picture is owed.

# Goal

There is a measured figure for what a writing command costs in the
status path, and a fix only if the figure asks for one.

# Acceptance Criteria

- A measured per-write figure on a release build, at 1,000 notes and at
  10,000, for a command that writes and therefore restates — once with
  nothing owed and once with a picture owed, so the owed walk's share
  is its own number.
- The figure and the method are written on the page the status is
  specified on, so the next person compares rather than re-measures.
- A change is made only if the figure shows one is needed; if it does
  not, the task closes with the figure and says so.
- `cd core && cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings` and `cargo test` are clean.

# Evidence

- `F109`'s `50-result.md` — the review that raised it
- `core/crates/keepclone-core/src/application/sync.rs:267-290` —
  `restate` and its doc comment (at f39b230, `405-423`)
- `B107`'s review, 2026-09-25 (its `50-result.md`, Findings to file):
  about 4 ms a keystroke, debug build, while a picture is owed
- `core/crates/keepclone-core/src/account/attachments.rs:268-289` —
  `notes_with_owed_attachments`; `B107`'s `30-plan.md` V2 — the fold
  left to this task
- `core/crates/keepclone-core/src/application/status.rs` — the reads it
  derives the status from
- `T024`, `T027` — the neighbours
- `ADR-0032` — the status this path exists to answer
