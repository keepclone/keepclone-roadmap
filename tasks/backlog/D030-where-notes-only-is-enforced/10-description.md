# Correct where the deletion decision says 'notes only' is enforced

# Abstract

ADR-0013, the deletion decision, rules that when a device rejoins, a
record missing from the account counts as deleted only if it is a note,
and adds that the app enforces this by asking the domain layer rather
than by naming notes in the sync code. That described the old Dart
client: the core names notes in its sync code itself (B158), so a
developer reading the record looks for a mechanism that does not exist.
The decision stands; the maintainer chooses whether the clause goes, is
reworded, or the code should change instead.

# Context

Found in `B158`'s execution (its `40-log.md`: "Not revised (only binds
were authorised); listed under findings") and raised again in its
review.

```yaml
doc/adr/0013-deletion-via-tombstone-and-purge.md:
  239      "2026-08-12 — The resurrection half was built (task F012)"
  267-271  "Notes only. For any other kind an absence is not a deletion
           to act on (ADR-0027 §3), which the client expresses by asking
           the domain rather than by naming notes in the sync layer."
core/crates/keepclone-sync/src/store.rs
  (fix/B158-forget-on-rejoin-what-the-account-deleted):
  225-241  await_reread: "Notes only: for an account record an absence
           is not a deletion to act on (ADR-0013's 2026-08-12 entry,
           ADR-0027 §3)"; `WHERE type = ?1`,
           params![RecordType::Note.wire_name()]
```

`B158`'s log notes the core's engine is type-aware throughout (fork,
apply), so naming the note type there follows the core's own
structure; there is no domain port the sync crate asks.

## Which kind of change it is

The reasoning (an absence means deletion for a note, and nothing for an
account record) is untouched; only the clause on *where* the rule is
expressed is wrong. Under `doc/adr/00-RULES.md` a record is changed by
the maintainer; whether a mechanism clause is a clarification or takes
a Revisions line is theirs to say. The maintainer's ruling of 2026-09-23
(quoted in `F117`: a record states the target and why, not how and
when things were done) suggests dropping the clause rather than
rewording it into history.

## Open questions

- Drop the clause, or reword it to the core's mechanism?
- Or is the clause the intent, and the core should ask the domain
  (then this is a core task, not a D)?

# Goal

`ADR-0013` says nothing about how "notes only" is expressed that the
core contradicts.

# Acceptance Criteria

- The maintainer has chosen between dropping and rewording the clause
  (or ruled the code wrong, and this task is re-typed).
- `ADR-0013`'s 2026-08-12 entry no longer claims the rule is expressed
  "by asking the domain"; no history narration is added.
- `cairn adr check` is clean.

# Evidence

- `doc/adr/0013-deletion-via-tombstone-and-purge.md:239, 267-271` (at
  d4517683)
- `core/crates/keepclone-sync/src/store.rs:225-241` on `B158`'s branch
- `B158`'s `40-log.md` (the ADR-0013 finding)
- Depends on `B158`: `await_reread` lands there
