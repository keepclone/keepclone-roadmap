# Execution log

## 2026-09-10 — baseline

```
cairn adr check                      no findings
cairn arch check                     no findings
cairn adr for .../note_record_handler.dart
                                     ADR-0013, ADR-0022, ADR-0023, ADR-0033
grep -c 0034 doc/adr/README.md       0
grep -n "^built:" doc/adr/0014-*.md  7:built: none
```

## 2026-09-10 — a gate line that could never fire

`grep -n "429, quota" doc/adr/0028-outbox-gate.md` was written into the
plan's done gate to prove ADR-0028's §3 classification stays untouched —
the boundary that keeps that correction with `F077`. It matched nothing at
baseline: the sentence wraps between `429,` and `quota`, so the string does
not exist on any single line and no edit to this record could ever have
moved it.

A line that cannot fail is worse than no line, because it reports success
either way. Replaced with `grep -n "Temporary . unreachable"`, which is on
one line (122) and is the head of the same sentence.

Recorded rather than silently fixed because the defect is mine: this task
was prepared and executed in one session, and a gate line nobody checked
against the tree is exactly what preparing and executing in one pass makes
easy to miss.

## 2026-09-10 — a drift in the index that predates this branch

`cairn adr list --table` renders from the records; `doc/adr/README.md` is
hand-kept and the two are reconciled by reading. ADR-0015's row had lost
three words from its `built_note` — the index said "the rebalance is not
built", the record says `the rebalance in "Rebalancing" is not built`.

Repaired, because this task writes a row into that table and leaving a
known-wrong row beside it is worse than the one-word fix. It is not a
symptom of this change: it is on `main`, and the baseline above would have
caught it if the table comparison had been a command rather than a prose
instruction in the gate. That is the second thing this session found by
running the gate before editing, and both were the gate's own fault.
