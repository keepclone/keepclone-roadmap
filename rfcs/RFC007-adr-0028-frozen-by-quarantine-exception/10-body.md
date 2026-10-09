# Should ADR-0028's outbox-gate list say that a missing-history hold does not freeze the outbox?

# Background

What the person sees. A note on their phone is missing a change made
elsewhere because the server no longer has the history that change
builds on. Under RFC003 (option B, 2026-10-09) the sync screen names
the note and asks for a report, Delete forever on it is refused, and
the person's own edits to that note keep reaching their other
devices. B147 builds it.

The mechanism. ADR-0024 says a row this device cannot apply is
quarantined, and that a quarantined record's outbound work is frozen.
B147's revision of ADR-0024 (authorised by RFC003) lifts two parts of
that freeze for the one error type `missing-history`: the outbox gate
(deltas go out) and the inbound order (later rows still apply). The
checkpoint and the compaction stay off.

ADR-0028 (`doc/adr/0028-outbox-gate.md`, line 104) lists why the gate
holds a row:

```
rejected-permanently     (the server said never; see classification)
frozen-by-quarantine     (ADR-0024: the record is quarantined on pull)
needs-a-newer-writer     (ADR-0026: the record's read-only rung)
```

After B147 the second line is true of every quarantine hold but the
`missing-history` one. `doc/adr/00-RULES.md` asks that a record a
change touches is updated in the same pass. RFC003 named ADR-0024
only, and an ADR changes only on the maintainer's word, so B147's
executor left ADR-0028 alone and reported it.

B147 does not wait on this answer: its behaviour is RFC003's, and the
line is a reason list in a record. If A is chosen, the clause lands
as a doc commit of its own after B147.

# Discussion

The criterion: whether the gate's reason list should carry the
exception or only point at the record that does. ADR-0028's own
decision 1 says a held row records its reason so no surface downstream
re-derives it; a reader of the reason list is such a surface. Option
A keeps that promise with one clause. Option B keeps ADR-0028
untouched at the price of a list that is one exception short.

Neither option changes ADR-0028's reasoning (its claims are logical:
the gate holds for a typed reason, and nothing forks at the gate), so
no Revisions entry is proposed under A.

# Reviews
