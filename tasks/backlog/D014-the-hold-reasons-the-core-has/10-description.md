# Write down the hold reasons the core actually has

# Abstract

The only page describing the outbox gate documents five hold reasons
where the core has three, and it sits in the tree `F117` freezes — so a
shell reading it builds two reasons no screen can ever receive.

# Context

```yaml
frontend/doc/architecture/outbox-gate.md:55-90
  frozen-by-quarantine, frozen-by-owning-domain, needs-a-newer-writer,
  conflict, rejected-permanently
core/crates/keepclone-core/src/application/messages.rs:1130-1138
  enum HoldReason { FrozenByQuarantine, RejectedPermanently,
  NeedsANewerWriter }
```

Two of the five have no counterpart. `conflict` is explainable — the
core forks into a copy and a notice rather than holding a row
(`ADR-0040`, `ADR-0027`) — and `frozen-by-owning-domain`, which
`ADR-0030` introduced, has no visible equivalent at all, and `ADR-0040`
supersedes `ADR-0030`.

`F115` is building the sync surface off this page because there is no
other. A screen drawn from five reasons has two branches that cannot
fire, and nobody reading the code afterwards can tell whether they are
dead or unfinished.

# Goal

The hold reasons are written down once, where the shell being built
will read them, and they are the reasons the core has.

# Acceptance Criteria

- The three reasons the core answers are documented under
  `core/doc/architecture/`, each saying what puts a row in that state
  and what takes it out.
- `frozen-by-owning-domain` is settled explicitly: either the core is
  missing it and a task says so, or `ADR-0040` superseding `ADR-0030`
  removed it and the record says that.
- `conflict`'s absence is stated, pointing at the copy and the notice.
- `ADR-0028`'s `binds:` names the page that now describes the gate.
- `cairn adr check` is clean.

# Evidence

- `F115`'s preparation — five reasons documented, three implemented
- `frontend/doc/architecture/outbox-gate.md:55-90`
- `core/crates/keepclone-core/src/application/messages.rs:1130-1138`
- `ADR-0028`, `ADR-0030`, `ADR-0040`
- `F117` — which freezes the tree holding the only page that describes
  the gate today; the maintainer removes it when he chooses
