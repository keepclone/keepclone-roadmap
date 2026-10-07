# Result

## Commit

Committed by this session on branch
`doc/D024-decisions-index-matches-the-records`, tip `68807661 (rebased by the lead onto main 08302a20 as 688e613c)`, from
base a9ad5609; the lead passed on the maintainer's permission.

```text
doc(adr): make the decisions index say what the records say

Ten rows of the table in doc/adr/README.md carried an older built_note
than their records, so the index told a reader what the records no
longer say. The table is pasted again from cairn adr list --table.

ADR-0018's built_note said no shell syncs through the core; the
Android shell does (F100). It now names the browser's shell (F099) as
the part not built.

Closes D024
```

## Summary

The README's decisions table is now exactly what `cairn adr list
--table` prints. Ten rows changed: 0015, 0016, 0018, 0027, 0031, 0032,
0038, 0039, 0040, 0041. ADR-0043's row already matched (B111 landed
first). ADR-0018's `built_note` no longer claims that no shell syncs
through the core.

## Acceptance Criteria

```yaml
no_row_differs:
  evidence: >-
    git diff --no-index --exit-code of the README's "|" lines against
    `cairn adr list --table`: exit 0, empty output
  can_fail: on base a9ad5609 the same diff showed 10 rows differing
ADR-0018_built_note:
  evidence: >-
    git diff of doc/adr/0018-records-on-the-wire.md: only the
    built_note lines change; it now reads "the Android shell syncs
    through the core (F100), the browser's shell is not built (F099)"
  can_fail: base text "no shell syncs through the core yet (F099, F100)"
no_other_record_changes:
  evidence: >-
    git diff --stat a9ad5609: two files, doc/adr/0018-records-on-the-wire.md
    (3 lines of built_note) and doc/adr/README.md (20 lines = the ten
    rows out and in); no `built`, `revised`, edge or prose change
adr_check_nothing_new:
  evidence: "`cairn adr check`: no findings, on base and after"
```

## Changes

```yaml
doc/adr/0018-records-on-the-wire.md: built_note names the Android
  shell as built (F100) and the browser's shell as not built (F099)
doc/adr/README.md: the ten drifted rows of the table, as the command
  renders them; prose untouched
```

## Tests

```yaml
cairn adr check: no findings (base and after)
cairn arch check: no findings (base and after)
cairn context doc/adr/README.md: no binding record, no trap; lists
  B114 (ready) and D024
row diff: empty after, 10 rows on base
pre-commit hook: no findings
```

No cargo, flutter or device checks: the change is two doc files.

## Documentation

Only the two files above. The README's prose stays, per the plan. Per
the lead's acceptance of the plan's veto rows (2026-10-07): ADR-0038's
long `built_note` stays as is; no `## Revisions` entry or `revised`
date for ADR-0018; `built` stays `partial`.

## Steps the lead's brief took over

- Status changes: no `roady task start` or `roady task review`; the
  task is left in-progress for the lead.
- The commit: made by this session with the lead's passed-on
  permission; nothing committed in the store.

## Follow-up

None filed. B114 (ready) will change ADR-0032's record and must
re-paste its own row, as the plan's Risks says.
