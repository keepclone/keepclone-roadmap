# Result

## Commit

Committed under the lead's permission, on branch
`doc/D026-correct-where-a-waiting-change-is-kept`, from 484bc7cb as 4c6825cb, rebased by the lead onto main 2ac55037 as e0c09c62:

```text
doc(adr): say a waiting change waits beside its record, as ADR-0040 does

ADR-0028 said a pulled row whose predecessor had not arrived waits
inside the document. The core keeps it on the device beside its
record, which ADR-0040 r7 and its 2026-09-26 revision already say.
The reasoning is unchanged; the reason for the wording is in
ADR-0040's revision, so ADR-0028 gets no entry of its own.

Closes D026
```

## Summary

One sentence of ADR-0028 §1 ("A held row freezes its record's
checkpoints too") now says a waiting row waits beside its record for
a predecessor that has not arrived, and points at ADR-0040 r7. The
argument is unchanged.

## Acceptance Criteria

- **§1 no longer says "waits inside the document"; it says beside its
  record and points at ADR-0040 r7.** `git grep -n "waits inside the"
  -- doc/adr`: one hit (ADR-0028:113) at 484bc7cb, none on the branch.
  ADR-0028:113-116 now reads "held, or waits beside it for a
  predecessor that has not arrived ([ADR-0040](...) r7)".
- **No other sentence changes; no Revisions entry, no `revised`
  date.** `git diff --stat 484bc7cb`: one file, 4 insertions, 2
  deletions, all inside lines 113-116; the frontmatter and the
  Revisions section are outside the hunk.
- **`cairn adr check` reports nothing new.** "no findings".

## Changes

- `doc/adr/0028-outbox-gate.md`: the last sentence of the "A held row
  freezes its record's checkpoints too" paragraph.

## Tests

`cairn adr check`, `cairn arch check`: no findings.
`cairn context doc/adr/0028-outbox-gate.md`: no record or trap binds
it; F040 (backlog) names it. The commit hook ran the same checks: no
findings. No product code changed.

## Documentation

This task is documentation. Left alone, as the plan says: ADR-0040,
`core/doc/architecture/document.md`, every other line of ADR-0028.

## Follow-up

None.

## Steps the lead took over

Status changes, `roady task review`, the store commit. The worked
repository's commit was made here under the lead's permission.
