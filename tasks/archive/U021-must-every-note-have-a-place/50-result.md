# U021 result

## Summary

Decided by the maintainer on 2026-10-03: **every note has a rank**, as a
guarantee of the data model. The rank is a required type, so every path
that creates a note writes one; a pulled note without a valid rank is a
bug, logged and held. No code changed here.

## Where it is recorded

```yaml
ADR-0015: r4, "Every note has a rank", alternatives, the 2026-10-03
  revision; depends_on ADR-0024, which holds the broken record
doc/adr/README.md: the ADR-0015 row
```

## Tasks it produced

```yaml
T112: builds it - the note's registers typed, rank: Rank required, a
      pulled note without a valid rank logged and held (the rule was
      refined the same day, from repair at intake to hold; see the
      description)
U023: its own change only (the edited time), and B188's move naming
      neither neighbour
B188: deprecated; its foreign ranks become held records under T112
B085: archived, not edited; T112 removes the path it added for notes
      nobody placed
```

## Noticed

- ADR-0039's `built_note` and index row still said no shell renders
  the note; F100 is done. Corrected in the same pass (U023's ADR edit).
