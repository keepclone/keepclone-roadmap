# D030 — plan

Prepared 2026-10-07 against `main` at 484bc7cb, under a lead; the
maintainer was away. Still needed: the clause is unchanged.

## Held for the maintainer

**Do not execute until the maintainer has chosen A, B or C**
(`10-description.md`, "Put to the maintainer"). ADR-0013 holds
preference claims (r4, r5), and `doc/adr/00-RULES.md` ("What an agent
may change") sends a change to such a record to the maintainer. The
plan below is option A, the recommendation. On B the executor applies
the maintainer's wording in the same place; on C this task is re-typed
and this plan is void.

**Execute only after `B182` is on `main`.**

## Open to veto

| # | Default taken | Why | The alternative |
|---|---|---|---|
| V1 | No Revisions line and no `revised:` date for the edit. | The maintainer's ruling of 2026-09-23: removing prose that carries no reasoning gets neither. | A Revisions line naming the correction: noise the ruling rejects. |
| V2 | No pointer from the record to where the rule is enforced. | `core/doc/architecture/sync.md` already says it, under a trap that binds `store.rs` and `rejoin.rs`, so `cairn context` hands it to the reader of the code. | A link to that section: a "how" in the record. |

## Analysis

```yaml
doc/adr/0013-deletion-via-tombstone-and-purge.md (484bc7cb):
  248:     the 2026-08-12 entry starts
  276-280: the clause (quoted below)
core/crates/keepclone-sync/src/store.rs:232-241: await_reread names
  the note type; fork.rs, apply.rs, checked.rs, blobs.rs do the same
core/doc/architecture/sync.md, "A rejoin finds a purge by absence":
  "Only notes, and only stored ones" — where the rule lives
```

## Implementation Strategy

Option A. In `doc/adr/0013-deletion-via-tombstone-and-purge.md`,
replace exactly this sentence:

> **Notes only.** For any other kind an absence is not a deletion to
> act on ([ADR-0027](0027-fork-detection-and-resolution.md) §3), which
> the client expresses by asking the domain rather than by naming
> notes in the sync layer.

with:

> **Notes only.** For any other kind an absence is not a deletion to
> act on ([ADR-0027](0027-fork-detection-and-resolution.md) §3).

Re-wrap the paragraph's lines to the file's width; change no other
word.

## Files to Modify

```yaml
doc/adr/0013-deletion-via-tombstone-and-purge.md: the one sentence
```

## Task Checklist

1. Confirm the maintainer's choice is recorded in the task, and
   `B182` is on `main`; rebase onto it.
2. Check the assumptions below.
3. Replace the sentence.
4. Grep the diff for history words ("no longer", "used to", "was");
   none may appear.
5. Run the Definition of done.

## Boundaries

- The one sentence. No frontmatter field (`revised`, `binds`,
  `rationale`, edges), no other Revisions entry, no other paragraph.
- **`B182`'s part of ADR-0013**: the new Revisions entry at the top of
  `## Revisions` ("A purge is refused over a change its device has not
  applied") and its `revised:` date. Leave both as they land.
- **`B183`'s part**: the paragraph "The trash period is client-side
  metadata …" (at 484bc7cb lines 104-112, which names `NoteService`
  and ADR-0023) and the 2026-08-13 entry. `B183` revises them.
- ADR-0023, ADR-0027 §3 and `doc/architecture/records.md:74-76`: the
  same question in a wider form; the maintainer's, not this task's.
- No code: `store.rs` and its comment, which cites "ADR-0013's
  2026-08-12 entry", stay true after the edit.
- `D029` and `D035` touch no file in common with this task.

## Definition of done

```sh
cairn adr check
cairn arch check
cairn context doc/adr/0013-deletion-via-tombstone-and-purge.md
cairn adr graph ADR-0013
```

No cargo or Flutter check: no code changes.

Assumptions about the tree (after `B182`):

- The sentence is in the 2026-08-12 entry, word for word as quoted.
- The phrase "asking the domain" appears in no other file under `doc/`
  or `core/doc/`.

## Risks

- `B182` or `B183` rewrapped the entry: the quoted text still matches
  word for word; only the line numbers move.
