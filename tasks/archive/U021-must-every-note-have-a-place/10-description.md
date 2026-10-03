# Decide whether every note must have a place in the manual order

# Abstract

It was settled earlier (F026) that every note has a place in the manual
order, but the core accepts notes without one, shows them at the top of
Notes above the notes the person arranged, and can even make one itself.
So every part of the app that reads the order handles a case the settled
rule said would not exist. Nobody has decided whether the rule still
stands now that the core has replaced the old client.

# Context

Found in `B085`'s preparation, 2026-09-27 (its `30-plan.md`, Rejected
on the way: "rank every unranked note on pull or at the view: a write
no command asked for; F026's invariant is a separate question").

**From the person's side.** A note arrives that has no place in the
manual order — written by another build or another program on the same
account, or made here while the account's first note carries a place
this build cannot put anything before. Today it shows at the top of
Notes, above every note the person arranged, until they drag a note
beside it; the drag then gives it and every other such note a place
(`B085`). Under `F026`'s rule it would have had a place from the
moment it existed, and nothing on screen would tell the two kinds of
note apart.

```yaml
settled (F026, 2026-08-15): "Every note carries a rank, rather than
  the column staying nullable and the query interleaving ranked and
  unranked notes ... which would make a drag between a ranked and an
  unranked neighbour undefined"
the core, read at eb105d44:
  views.rs:196-200     a note with no rank stands first, by id
  account/notes.rs:1021 rank_above_every_note: rank_between(None,
                       lowest).ok() - a refused lowest leaves the new
                       note unranked
  keepclone-sync/src/fork.rs:302-330 the conflict copy: the same .ok(),
                       the copy keeps the note's own rank
  a pulled note:       admitted with its rank register absent or not
                       text (ADR-0024 holds only what cannot be applied)
  B085 (ready):        a drop beside an unranked note ranks the whole
                       unranked run, the checklist's way (D16)
```

## The question

Should the core make sure every note has a place in the manual order,
or keep admitting notes without one?

**A — every note has a place (restore F026's rule in the core).** The
core gives a note a place when it makes one (a new note or a copy
always gets a rank, re-ranking what it must, as `B085` does), and when
a pull brings one without.

```yaml
for:
  - one case in every reader: the views, a move, the checklist's
    order and B085's run lose their unranked branch, or keep it only
    as a guard
  - matches what the person was promised by F026 and what the old
    client did
against:
  - ranking a pulled note is a write no command asked for: a snapshot
    pushed per note, on every device that pulls it, unless one device
    is chosen, and two devices ranking the same note at once mint
    twins (B077's case)
  - it writes over another build's record, which may rank it again its
    own way
```

**B — admit a note without a place, and say so (the core as it is).**
The rule becomes "a note nobody placed stands first until a drag
beside it places it", and `F026`'s settled line is superseded in the
architecture docs.

```yaml
for:
  - no write nobody asked for, no sync traffic from reading
  - what B085 already builds; nothing else changes
against:
  - every reader keeps two cases for good, and B188's foreign ranks
    stay a third
  - a new note made while the lowest rank is foreign still lands
    unranked, above the person's first note, by the core's own act
```

A middle is possible: the core never *makes* an unranked note (new
notes and copies always get a place), but admits pulled ones as in B.

**Against Keep.** Keep has no note without a place: its order is the
service's, and every note is in it from the moment it exists.

## Answered by the maintainer on 2026-10-03

**A, as a guarantee of the data model.** Every note has a rank from
the commit that creates it: every path that creates a note writes one
(a new note, a conflict copy, the "Keep mine" copy, a future importer,
which may place notes where it likes but must rank them). When a pull
is applied, a note whose rank is missing, or one the core would never
mint (empty, outside `a`-`z`, ending in `a`), is given one, before
every ranked note. Nothing past the intake meets a note without a
usable rank, and the core's rank becomes a plain string.

What changed the answer: no other build of this app exists and none
has shipped, so only another program on the same account can write a
note without a rank. The cost argued against A above (a write nobody
asked for, sent back once per device) only arises for such a note, and
`U023`'s answer (a change of place is not an edit) keeps the repair
out of the Last edited sort. Read as a stand-in at the view, a missing
rank stays a second case in every reader; held as a record that cannot
be applied, the note disappears for the person. Both rejected.

The middle and B are rejected with them. `B188` (foreign ranks) is
absorbed: the intake repair removes every symptom it lists, and its
move naming neither neighbour moves with it. The implementation is
folded into `U023`, which it depends on.

Recorded in ADR-0015 (r4, "Every note has a rank", its 2026-10-03
revision).

**Refined the same day.** Typing the note's registers (`T112`) made
the maintainer choose one rule for every broken stored field: a pulled
note without a valid rank is a bug, logged as an error and held
(ADR-0024), not repaired at intake. The rank is a required type, and
`T112` builds it all; `U023` keeps only its own change. ADR-0015 says
the final form; its edge to ADR-0039 r22, which existed for the
repair, became one to ADR-0024.

# Goal

The maintainer's answer, recorded where the ordering rule lives, and
the tasks it produces.

# Acceptance Criteria

- The answer (A, B or the middle) is written down with its reasoning:
  an ADR-0015 revision if it changes what a rank is on the record, or
  the page in `core/doc/architecture/` that describes the manual order.
- `B085` and `B188` are updated to match it (both assume B today).
- An implementing task is filed if the answer is A or the middle.

# Evidence

- `B085`'s `10-description.md` ("How an unranked note arises") and
  `30-plan.md` (Rejected on the way, Boundaries), 2026-09-27
- `F026`'s `10-description.md`, "Answered by the user on 2026-08-15"
- `views.rs:196-200`, `account/notes.rs:1021-1041`,
  `keepclone-sync/src/fork.rs:302-330` at eb105d44
