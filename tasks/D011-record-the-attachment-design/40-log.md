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

## 2026-09-10 — review finding: ADR-0034 read as a wire format

The maintainer, reviewing, asked why `mime`, `width` and `height` are put
unencrypted on the wire, and whether the metadata could not be hashed into
the attachment instead.

They are not on the wire. The record showed a JSON block of the note
payload without saying which side of the envelope it sits on, so it reads
as one — the payload is sealed whole into `data` before anything is sent
(`sync_codec.dart:122-150`), and those fields are exactly as private as
`title`. The misreading is the record's fault, not the reader's.

Fixed by naming the envelope where the JSON appears, and by adding the
section the question showed was missing: what the wire carries, and that
the field is authenticated by the note's own seal rather than by the blob's
hash.

The alternative the question proposed — metadata inside the blob, so one
address covers it — was not in the `alternatives` list and should have
been. It loses to ADR-0031: a card's height is predicted before any blob is
fetched, and that test allows no tolerance, so dimensions have to be
readable without the bytes. Added as a claim (r5) and a rejected
alternative with that reason, so the next reader gets the answer without
asking.

Recorded because it is a correction from the user, and because the lesson
generalises: a record showing a payload has to say which side of the seal
it is on. Every other decision that prints a JSON block is worth the same
look.

## 2026-09-10 — correcting the entry above

"Every other decision that prints a JSON block is worth the same look" was
a guess, and checking it cost one command: ADR-0034 is the only record in
the corpus that prints a payload as JSON. ADR-0033 decides a payload field
without showing one, and ADR-0018 names the encryption fifteen times.

So there is no sweep to schedule. The lesson stands for the next record
that prints a payload; it is not a finding about the ones that exist.
