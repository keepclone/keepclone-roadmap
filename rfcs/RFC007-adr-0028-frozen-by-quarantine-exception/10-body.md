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

### engineering (agent) 2026-10-09

Checked against `main` 3835d23d and B147's branch tip 3156cb15.
ADR-0028's claims r1-r5 are all `logical`, so an agent may propose
the wording (00-RULES, "What an agent may change"). Line 104 is the
`frozen-by-quarantine` line. The proposed clause is true of B147's
code: `seal.rs` `gate_hold` asks `store::is_frozen_by_quarantine`,
which skips rows whose `error_type` is `missing-history`; the
checkpoint stays off because `Sealer::kind_for` → `frozen` still asks
`is_quarantined` and `is_waiting`, which count every held row.

1. **Records and contracts touched.** A: one line of ADR-0028's
   decision 1; no slice, no trap, no wire or schema contract. B:
   nothing. Neither option breaks a record. B147 already put the
   exception in ADR-0024 (2026-10-09 revision) and in
   `doc/architecture/sync-loop.md`'s gate list, so under B ADR-0028's
   reason list is the one place left that reads as if every
   quarantine hold freezes the outbox. ADR-0028's Revisions entries
   need no clause: 2026-09-17 records that the core's gate holds for
   three reasons, and after B147 it still holds for those three (a
   missing-history hold adds no reason, it removes one case); the
   2026-09-25 entry (lines 255-264, not 265-290) is about
   `record_deleted` and does not touch the quarantine. Both are dated
   accounts of that day's change, and editing them would rewrite
   history. The motivating paragraph (lines 89-92) and "To change"
   (line 238) describe ADR-0024 §2 as it was decided; they also need
   nothing.
2. **Core or shell.** A: not relevant to code placement; it is a doc
   line. The rule it points at lives in the core's sync crate, behind
   one store read, as RFC003 asked.
3. **Scope of complexity.** A: one clause in one file, no new name.
   It reuses `missing-history`, the error type B147 introduces, and
   "checkpoint", ADR-0040's word, so no second name for either. No
   Revisions entry is right: ADR-0028's reasoning does not change, and
   the record that changed (ADR-0024) carries the why.
4. **Test.** A: no test fails if the clause is worded wrong; it is
   prose, and `cairn adr check` reads only the format. The behaviour
   it describes is covered on the host by B147's tests in
   `core/crates/keepclone-sync/tests/notes.rs` and
   `keepclone-core/tests/application_sync.rs`. A wrong clause is found
   only by reading it against `gate_hold`, which this review did.
5. **What is documented, and undoing it.** A documents where the
   exception is written (ADR-0024), not how it works: a pointer, as
   decision 1's own "a surface does not re-derive the reason" asks of
   a reader of the list. Going back is reverting one line. One nit,
   not a condition: "keeps only the checkpoint off" is exact for the
   outbox; the hold also keeps local compaction and Delete forever
   off, which ADR-0024 says and this list need not.

Conditions for A: land it only after B147 merges, as its own doc
commit; if B147's review changes `gate_hold` or the store read it
asks, re-check the clause against the merged code first.

Verdict: accept.
