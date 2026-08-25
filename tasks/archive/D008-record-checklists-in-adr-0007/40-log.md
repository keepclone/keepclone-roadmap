# Log

## Baseline, before the first edit

The plan's mechanical gate lines on `main` at `6a1bee8`. Every one reads
the state the plan predicted, and none contradicts its own expectation.

```text
cairn adr check                              no findings
ADR-0007  built: full                        absent
          depends_on: [ADR-0006]             absent
          revised:                           absent
          owner: user                        absent
          ## Revisions / ## Relations        absent
          rationale claims                   2
          alternatives                       1
cairn adr graph ADR-0007                     depends_on -, depended on by -
cairn adr graph ADR-0006                     depended on by ADR-0031
cairn adr for checklist_view.dart            0 hits for ADR-0007
cairn adr for checklist_order.dart           0 hits for ADR-0007
grep "fight" ADR-0006                        3
doc/adr/README.md row 58                     "Accepted, not built"
grep -r the dead ADR-0007 filename           3
fvm flutter test                             (below)
```

`cairn adr graph ADR-0006` already carries one reverse edge, from ADR-0031.
This task adds ADR-0007 beside it rather than giving ADR-0006 its first.

## The rank needed a claim the plan did not enumerate

`30-plan.md`'s step 3 lists the claims to add and the note's own rank is not
among them: the plan put the rank in `## Relations`, which is where its
*relationship to ADR-0015* belongs, and nowhere did the record say why a
rank exists at all. Drafting caught it — the body asserted "sorted by
unticked before ticked, then by each line's own rank" one section before
anything argued it.

So the record gained a claim and a section the plan did not ask for: once
the sink is a real move, the document stops recording where an unticked line
belongs, and *put it back where it was* needs somewhere to keep where it
was. That is why the rationale landed at ten claims against a gate written
for eight.

The same pass corrected the intro, which had called hiding one of the three
forced calls. It is not: the ticks and the indentation going is Keep
(`r9`, empirical), and every line staying where the sinking put it is the
maintainer's call (`r10`, preference). The three forced shapes are the sink,
the rank and the flat indent.
