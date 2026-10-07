# Correct where ADR-0028 says a waiting change is kept

# Abstract

ADR-0028, the decision on holding changes back, says a pulled change
whose predecessor has not arrived "waits inside the document"; it
waits beside its record on the device (`B143`), and ADR-0040's revision
of 2026-09-26 already says so. A developer reading ADR-0028 is told of a
place the core does not use. It is a wording fix the maintainer approves
at acceptance: the reasoning does not change, and no revision entry is
added.

# Context

```yaml
doc/adr/0028-outbox-gate.md:109-114 (at 484bc7cb):
  "A held row freezes its record's checkpoints too: ... so a checkpoint
   sealed while a row of the record is held or waits inside the
   document would claim to cover a row it lacks."
doc/adr/0040-notes-sync-as-encrypted-deltas-and-checkpoints.md:
  60-66    r7: "waits on the device, beside its record, and is imported
           again when the record takes a row"
  368-382  Revisions, 2026-09-26: "waits in the document" does not hold
           for a record read from its stored row; the delta waits beside
           its record, sealed; a device does not checkpoint or compact a
           record while a delta of it waits
the other mentions:
  core/doc/architecture/document.md:1753 describes the Document
  type's own in-memory pending import, which is still true there
```

## Which kind of change it is

**A clarification, not a reasoning change.** ADR-0028's argument — a
checkpoint names the position its writer pulled through, the server
deletes the record's deltas at or below it, so sealing one while a row
is held or waits would claim a row it lacks — stands word for word.
Only where the waiting row is kept changed, and that change was argued
and recorded where it belongs, in ADR-0040's 2026-09-26 revision. So
the edit is the consequential one `doc/adr/00-RULES.md` ("Never change a
record in isolation") asks for in the same pass as that revision, and
it carries no `## Revisions` entry of its own: the reason is in
ADR-0040's, and git holds the wording change.

The ADR edit is the maintainer's to approve; this task only proposes
the words.

## Proposed wording

```text
a checkpoint sealed while a row of the record is held, or waits beside
it for a predecessor that has not arrived
([ADR-0040](0040-notes-sync-as-encrypted-deltas-and-checkpoints.md)
r7), would claim to cover a row it lacks.
```

## Decided, open to veto

- No `## Revisions` entry and no `revised` date in ADR-0028. On
  2026-10-07 (`D033`) the maintainer changed status sentences in
  ADR-0027 and ADR-0041 with neither; this reason is already in
  ADR-0040's 2026-09-26 entry.

# Goal

ADR-0028 says where a waiting row waits in the words ADR-0040 r7 uses,
and its reasoning is otherwise unchanged.

# Acceptance Criteria

- ADR-0028 §1 no longer says a row "waits inside the document"; it
  says the row waits beside its record and points at ADR-0040 r7.
- No other sentence of ADR-0028 changes, and it gains no `## Revisions`
  entry and no `revised` date.
- `cairn adr check` reports nothing new.

# Evidence

- `doc/adr/0028-outbox-gate.md:109-114` (at 484bc7cb)
- `doc/adr/0040-notes-sync-as-encrypted-deltas-and-checkpoints.md:60-66,
  368-382`
- `B143` (the waiting row in `sync_waiting`); found in `B050`'s
  preparation, 2026-09-26
- `doc/adr/00-RULES.md`, "Never change a record in isolation"
