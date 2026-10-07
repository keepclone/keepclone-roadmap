# Plan

## Open to veto

| Default | Why | Alternative |
|---|---|---|
| Replace the one sentence with the text below | ADR-0040 r7 and its 2026-09-26 entry already argue where a waiting row is kept; this is the consequential edit `00-RULES.md` ("Never change a record in isolation") asks for | Cut "or waits inside the document" and say nothing about waiting rows |
| No `## Revisions` entry, no `revised` date | The reason is in ADR-0040's entry; `D033` (2026-10-07) fixed status sentences with neither | One line under ADR-0028's Revisions pointing at ADR-0040's |

Authority: every ADR-0028 claim is `logical`, so by `00-RULES.md` an
agent re-derives and proposes. This task is the proposal; the
maintainer approves it at acceptance.

## Analysis

```yaml
doc/adr/0028-outbox-gate.md:109-114: "A held row freezes its record's
  checkpoints too" -- the paragraph ends with the false clause
doc/adr/0040-...md: r7 (lines 60-65) and Revisions 2026-09-26
  (lines 366-380) say the delta waits beside its record, and a device
  does not checkpoint a record while a delta of it waits
core/doc/architecture/sync.md:108: the `sync_waiting` table
core/doc/architecture/document.md:1753: the Document type's in-memory
  pending import -- true there, not touched
```

## Implementation Strategy

One sentence in ADR-0028. Current text (lines 113-114):

```text
a checkpoint sealed while a row of the record is held or waits inside the
document would claim to cover a row it lacks.
```

Replacement:

```text
a checkpoint sealed while a row of the record is held, or waits beside
it for a predecessor that has not arrived
([ADR-0040](0040-notes-sync-as-encrypted-deltas-and-checkpoints.md)
r7), would claim to cover a row it lacks.
```

## Files to Modify

```yaml
doc/adr/0028-outbox-gate.md: that sentence only
```

## Task Checklist

1. Check the assumptions below.
2. Replace the sentence; keep the paragraph's other words and its
   line width (80).
3. Run the checks under Definition of done.

## Boundaries

- No other line of ADR-0028: not its frontmatter, rationale, `revised`
  or Revisions.
- ADR-0040 and `core/doc/architecture/document.md` stay as they are.
- `D024` re-pastes the README's table and `D027` edits
  `doc/adr/00-RULES.md`; neither touches ADR-0028, and ADR-0028's row
  does not change. Any order; land it before `D024`.
- No history narration ("no longer", "since B143").

## Definition of done

Checks: `cairn adr check`, `cairn arch check`,
`cairn context doc/adr/0028-outbox-gate.md`.

Assumptions about the tree:

- "waits inside the" occurs once in `doc/adr/`, at ADR-0028:113.
- ADR-0040 r7 still says the delta waits on the device, beside its
  record.

## Risks

- None beyond a wrong line number; the sentence is quoted above.
