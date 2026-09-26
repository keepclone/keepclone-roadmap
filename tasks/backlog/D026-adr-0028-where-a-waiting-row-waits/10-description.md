# Say in ADR-0028 that a waiting row waits beside its record, as ADR-0040 r7 does

# Abstract

ADR-0028 §1 says a checkpoint is frozen while a row of its record "is
held or waits inside the document". Since B143 a pulled row whose
predecessor has not arrived waits beside the document, sealed, in
`sync_waiting`, and ADR-0040's revision of 2026-09-26 re-derived r7 to
say so. ADR-0028 was not touched in that pass, so it still names the
old place. A wording correction, for the maintainer to approve.

# Context

```yaml
doc/adr/0028-outbox-gate.md:113-118:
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
  core/doc/architecture/document.md:1680, 1812 describe the Document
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

## Open questions

- Does the maintainer want a one-line `## Revisions` entry in ADR-0028
  pointing at ADR-0040's anyway? The default above is none.

# Goal

ADR-0028 says where a waiting row waits in the words ADR-0040 r7 uses,
and its reasoning is otherwise unchanged.

# Acceptance Criteria

- ADR-0028 §1 no longer says a row "waits inside the document"; it
  says the row waits beside its record and points at ADR-0040 r7.
- No other sentence of ADR-0028 changes; a `## Revisions` entry is
  added only if the maintainer asks for one.
- `cairn adr check` reports nothing new.

# Evidence

- `doc/adr/0028-outbox-gate.md:113-118` (at e185e52)
- `doc/adr/0040-notes-sync-as-encrypted-deltas-and-checkpoints.md:60-66,
  368-382`
- `B143` (the waiting row in `sync_waiting`); found in `B050`'s
  preparation, 2026-09-26
- `doc/adr/00-RULES.md`, "Never change a record in isolation"
