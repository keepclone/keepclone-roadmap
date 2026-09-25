# Result: D022

Branch `doc/D022-actor-serialises-transactions-not-waits`, tip `63f37ef`,
one commit on `b4eb290`.

## Commit

```text
doc(adr): say the core serialises storage transactions, not network waits

ADR-0038's one core behind messages was read as one command at a time,
network waits included, and guarantees were argued from that reading:
DeleteForever's stamp, MoveNote's neighbours, an activity reported only
after the pass. The hold is the shape of one async fn over &mut self,
and no decision chose it. The revision (r8, r9, a new section) states
the rule every guarantee is to stand on: one transaction. It gives the
lane contract for both bindings, why there is one writer, and the
seven structures rejected.

The sync page gains a trap: nothing in the engine refuses a second
record pass. It names what depends on there being one pass: the ack's
echo, which cannot see a pull already in flight; the ack's retire from
its own list; and the pass state the engine keeps. A checkpoint's
stamp is not at risk, because it is read in the transaction that
exports it.

Closes D022
```

## Summary

ADR-0038 records the rule the maintainer settled: the owner of the core
(the phone's actor, the browser's worker) serialises storage
transactions, not network waits. Every guarantee stands on one
transaction and never on "one command at a time, a pull only inside a
pass". Network-bound commands are parked and answered outside the
ordered lane, and a pass answers "accepted" and reports its end as an
event. The record gives the reasons for one writer, lists seven
rejected structures, and leaves the borrow mechanism open.
`core/doc/architecture/sync.md` gains the trap "One record pass is in
flight per device, and the engine does not refuse a second", bound to
`pass.rs` and `push.rs`.

## Changes

```yaml
doc/adr/0038-one-rust-core-and-a-shell-per-platform.md:
  revised: gains 2026-09-26
  built_note: line 20 split into three, naming the parked pass and the
    read inside the writing transaction as not built; line 21 untouched
  rationale: r8 (logical); r9 (empirical, citing pass.rs and push.rs in
    its claim, with the design note as evidence)
  alternatives: seven appended, as drafted
  body: "## One writer, and what it serialises" between The phones and
    Toolchains, with an SD of a keystroke during a parked pass
  Cost accepted, To change, Relations: one paragraph or sentence each
  Revisions: the 2026-09-26 entry, rewritten without past tense about
    the code and no longer than the draft
core/doc/architecture/sync.md:
  the trap, immediately before "A checkpoint is sealed only in a sync
  that pulled"
```

## Deviations from the plan

**The trap's reasons.** The code supports the design note's echo reason
and does not support its checkpoint-stamp reason:

```yaml
the ack's echo (push.rs record_ack) — rests on one pass:
  the contiguity test concludes "nothing interleaved" from a cursor
  that cannot see a pull already sent from it. The ack steps the cursor
  and retires the outbox rows. The in-flight page then brings this
  device's rows back with neither an own sequence nor an outbox row,
  and they are imported as foreign work and counted as received
a checkpoint's pulled_through_seq (seal.rs) — does not:
  the cursor is read in the transaction that exports the document, so
  no pull can split the stamp from what it stamps. Dropped from the
  trap and from the ADR sentence
```

The code also shows two reasons the design note does not give, and the
trap adds them:
- `record_ack` retires its batch from its own list, so a row a
  concurrent pull already retired is retired again, and a delta's size
  counts twice toward the checkpoint rule.
- A pass's state lives on the engine, where any second pass shares it:
  `pass_moved` is cleared at each pass's top, and `own_sequences`,
  `received_records` and `pulled_to_end` (which the transfer pass reads)
  exist once for both passes.

**Sentences worded differently from the plan's draft:**
- The trap's first sentence says the echo and the bookkeeping both
  depend on one pass. The draft said the pass assumes it is the only
  thing moving the cursor.
- ADR section, paragraph 3, last sentence: "the ack's echo and what a
  pass keeps between its steps rest on it". The draft said "the ack's
  echo and a checkpoint's pulled position (ADR-0040) rest on it". The
  new ADR section therefore does not link ADR-0040; it ties to ADR-0040
  through the trap only.
- ADR section, paragraph 2: only a pass is said to answer "accepted"
  and report its end as an event. The other network-bound commands are
  parked and answered outside the ordered lane, with no API shape
  claimed.
- The Revisions entry keeps the draft's claims without narrating the
  code in the past tense.
- r9 drops "already" and cites `pass.rs` and `push.rs` in its claim.

## Tests

The whole done gate was rerun at `63f37ef`; `40-log.md` has each line's
output. It showed no findings from `cairn adr check`, and `cairn arch
check` gave the baseline's ten unused notices and nothing else. `cairn
context` lists the new trap on `pass.rs` and `push.rs`, and still lists
the ADR-0032 trap on `application/sync.rs`. `adr graph` shows the
baseline's edges. `diff --stat` shows exactly the two files. The
narration, removed-line and task-id greps are empty, and the quoted
rule is found twice. No code changed, so no suite ran.

## Documentation

- Updated: ADR-0038, and `core/doc/architecture/sync.md` (the trap).
- Left alone, as the Boundaries say: `application-api.md` (its three
  arguments from the hold and the ADR-0032 trap are F151's), the code
  comments, ADR-0032, ADR-0040, ADR-0042, `doc/adr/README.md`,
  `bindings.md`, `mobile/doc`, the design note, and P001.

## Follow-up

- F151: its one-pass guard protects four things:
  - the ack's echo, whose `push.rs` comment "Contiguous with the
    cursor: nothing interleaved" states the assumption
  - `record_ack`'s retire from its own list
  - `pass_moved`
  - the engine-level `own_sequences`, `received_records` and
    `pulled_to_end`

  The checkpoint stamp needs no guard.
- Finding: `record_ack` retires rows from the batch it sent, not from
  what is still in the outbox, so a second `retire` of a delta adds its
  size to `deltas_bytes` again. This is harmless with one pass.
- Finding (from the plan): the `doc/adr/README.md` row for 0038
  disagrees with `cairn adr list --table`.

## For the maintainer at accept

- the 2026-09-26 Revisions entry
- the new section "One writer, and what it serialises", above all
  paragraph 2 (the lane contract) and the last sentence of paragraph 3
- the trap's middle paragraph, which is new wording rather than the
  plan's draft
