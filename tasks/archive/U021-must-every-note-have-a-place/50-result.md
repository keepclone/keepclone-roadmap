# U021 result

## Summary

Decided by the maintainer on 2026-10-03: **every note has a rank**, as a
guarantee of the data model. Every path that creates a note writes one
in the creating commit; the core repairs a missing or unusable rank
when a pull is applied. No code changed here.

## Where it is recorded

```yaml
ADR-0015: r4, "Every note has a rank", alternatives, the 2026-10-03
  revision; depends_on ADR-0039#r22 (U023's "a change of place is not
  an edit"), without which the repair would reshuffle the Last edited
  sort on every device
doc/adr/README.md: the ADR-0015 row
```

## Tasks it produced

```yaml
U023: re-scoped to build it, after its own change (the edited time);
      the acceptance criteria carry the rank guarantee
B188: deprecated, absorbed into U023, its move naming neither
      neighbour included
B085: archived, not edited; U023 removes the path it added for notes
      nobody placed
```

## Noticed

- ADR-0039's `built_note` and index row still said no shell renders
  the note; F100 is done. Corrected in the same pass (U023's ADR edit).
