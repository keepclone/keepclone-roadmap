# Empty the trash in one command, not one per note

# Abstract

The core has no command over a set of notes, so emptying the trash and
every batch action on the list is a loop in the shell — and what a
half-finished batch means gets decided twice, once per shell.

# Context

```yaml
core/crates/keepclone-core/src/application/messages.rs:26,69,73,83
  Command, and AddLabel, RemoveLabel and DeleteForever - each over one
  note id
F118 30-plan.md row V1
  "A batch is n per-note commands. The core has no command over a set
  of ids and no reply that reports a partial outcome"
F120 30-plan.md row V3 and its Implementation Strategy
  "Empty trash is n DeleteForever, over the ids the view answered" -
  "one loop over the ids the view answered, written in the trash
  screen"
```

Two shells are planned to write the same loop, and each has to decide
what happens when the fifth of twenty is refused: stop, carry on, what
to say. That is a rule, and `ADR-0038` puts rules in the core.

Emptying the trash is the sharpest case because it is irreversible and
because a person expects it to be one action.

# Goal

A batch over a set of notes is one command, and what a partial outcome
means is the core's answer.

# Acceptance Criteria

- The core takes a set of ids for the actions a batch uses, and answers
  what happened to each — or a shape that says as much in one reply.
- What a refusal part-way through leaves behind is defined and pinned
  by a test.
- `F118`'s V1 and `F120`'s V3 are resolved against the new shape, and
  neither shell holds the rule.
- `cd core && cargo test` is clean.

# Evidence

- `F120`'s preparation — an `EmptyTrash` or set-of-ids message would
  make partial outcomes the core's
- `F118`'s `30-plan.md` row V1, `F120`'s `30-plan.md` row V3
- `core/crates/keepclone-core/src/application/messages.rs:26`, `:69`,
  `:73`, `:83`
- `ADR-0038` — rule state is the core's
