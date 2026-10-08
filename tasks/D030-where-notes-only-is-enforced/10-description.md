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

## Re-read at 484bc7cb, 2026-10-07

`B158` has landed; the clause is unchanged, now
`0013-deletion-via-tombstone-and-purge.md:276-280` in the entry that
starts at :248. `store.rs:232-241` (`await_reread`) names the note
type, and so do `fork.rs`, `apply.rs`, `checked.rs` and `blobs.rs`.
Where the rule lives is already written where the code is described:
`core/doc/architecture/sync.md`, "A rejoin finds a purge by absence",
"**Only notes, and only stored ones**".

`B182` (in progress) adds a Revisions entry at the top of ADR-0013's
`## Revisions` and a `revised:` date; it does not touch the 2026-08-12
entry. This lands after it.

The third option reaches past ADR-0013: the clause echoes ADR-0023
(the sync layer knows nothing of any domain; "a switch on the kind
inside the sync layer" is a rejected alternative), and the core's sync
crate switches on the kind in several places. Whether ADR-0023 holds
for the core that way is a question about ADR-0023, ADR-0027 §3 and
`doc/architecture/records.md:74-76` ("Both are built"), not about this
clause; this task does not settle it.

## Put to the maintainer (2026-10-07, through the lead)

ADR-0013 holds preference claims (r4, r5), so under `00-RULES.md` a
change to it is the maintainer's. The exact sentence and its
replacement are in `30-plan.md`.

- **A (recommended): drop the clause.** The record keeps the rule and
  its reason; where it is enforced is the core's architecture page's,
  which already says it. Matches the rulings of 2026-09-23 and
  2026-10-07 (`D033`): a record states the target and why, and a
  sentence that carries no reasoning goes, with no Revisions line.
- **B: reword it to the core's mechanism.** Puts a "how" into the
  record, and states as built the shape ADR-0023 rejects.
- **C: the code is wrong; the core should ask the notes domain.** Then
  this becomes a core task under ADR-0023, wider than the rejoin.

# Goal

`ADR-0013` says nothing about how "notes only" is expressed that the
core contradicts.

# Acceptance Criteria

- The maintainer has chosen between dropping and rewording the clause
  (or ruled the code wrong, and this task is re-typed).
- `ADR-0013`'s 2026-08-12 entry no longer claims the rule is expressed
  "by asking the domain"; no history narration is added, and no other
  sentence of the record changes.
- `cairn adr check` is clean.

# Evidence

- `doc/adr/0013-deletion-via-tombstone-and-purge.md:239, 267-271` (at
  d4517683)
- `core/crates/keepclone-sync/src/store.rs:225-241` on `B158`'s branch
- `B158`'s `40-log.md` (the ADR-0013 finding)
- Depends on `B158`: `await_reread` lands there
- Depends on `B182`: it edits the same record's Revisions and dates
- `core/doc/architecture/sync.md` "A rejoin finds a purge by absence";
  `doc/adr/0023-records-route-to-their-domain.md` (alternatives,
  binds); `doc/architecture/records.md:74-76`, at 484bc7cb
