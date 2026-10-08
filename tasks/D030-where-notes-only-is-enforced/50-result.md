# D030 — result

## Commit

Committed by the executor under the lead's permission, on branch
`doc/D030-where-notes-only-is-enforced`, tip `c26b89cd` (base main
f9a6ec26):

```text
doc(adr): stop the deletion decision naming where 'notes only' is enforced

ADR-0013's 2026-08-12 entry said the client keeps the rejoin pass to
notes by asking the domain rather than naming notes in the sync layer.
The core names the note type in its sync crate, so a reader looked for
a mechanism that does not exist. The rule and its reason stay; where it
is enforced is the core's sync architecture page's (RFC002, option A).

Closes D030
```

## Summary

Option A of RFC002, as the plan drafts: one clause dropped from the
2026-08-12 entry of ADR-0013. The rule ("Notes only") and its reason
(ADR-0027 §3) stay; the claim about where the rule is enforced goes.
No Revisions line, no `revised:` date, no pointer to the core's page
(V1 and V2, the lead's decisions).

Removed, at base lines 278-280:

> , which the client expresses by asking the domain rather than by
> naming notes in the sync layer

The sentence now ends "…([ADR-0027](0027-fork-detection-and-resolution.md) §3)."

## Acceptance Criteria

- **The maintainer has chosen.** RFC002 (`state: accepted`,
  2026-10-09), `answer.chosen: A`, rationale ends "D030 drops
  ADR-0013's clause as its plan drafts."
- **The entry no longer claims "by asking the domain"; no narration;
  no other sentence changes.**
  - `grep -rn "asking the domain" doc core/doc`: at the base, one hit
    (`0013-deletion-via-tombstone-and-purge.md:279`); at c26b89cd, none.
  - `git diff --stat f9a6ec26`: one file, 1 insertion, 3 deletions.
    The one added line is the link line ending in "§3)." — no
    "no longer", "used to" or "was" in it.
- **`cairn adr check` is clean:** "no findings".

## Changes

```yaml
doc/adr/0013-deletion-via-tombstone-and-purge.md: >-
  the 2026-08-12 entry's "Notes only" sentence ends at the ADR-0027 §3
  reference
```

## Tests

Docs only; no cargo or Flutter check, as the plan says. Definition of
done, at c26b89cd:

```yaml
cairn adr check: no findings
cairn arch check: no findings
cairn context doc/adr/0013-deletion-via-tombstone-and-purge.md: >-
  outside every registry; no record binds it; no traps; tasks D030
  (in-progress) and F045 (backlog)
cairn adr graph ADR-0013: >-
  accepted, built full; depended on by ADR-0027 and ADR-0028; no edge
  changed
```

The pre-commit hook ran the same checks: "no findings" three times.

## Documentation

- Changed: ADR-0013, the one clause.
- Left alone: ADR-0023 and `doc/architecture/records.md:74-76` (T115's,
  per RFC002); `core/doc/architecture/sync.md`, which already says
  where the rule lives; `store.rs:281` and `tests/rejoin.rs:418`, whose
  comments cite the entry for "notes only" and stay true.

## Steps the lead took over

- `roady task ready` and `roady task start`: run by the lead.
- The commit in keepclone: made by the executor on the lead's
  permission.
- `roady task review` and any store commit: left to the lead; this
  log and result are uncommitted.

## Follow-up

None.
