# Result: D022

Branch `doc/D022-actor-serialises-transactions-not-waits`, tip `c8aa4b5`,
one commit on `b4eb290`.

## Commit

```text
doc(adr): say the core serialises storage transactions, not network waits

ADR-0038's one core behind messages was read as one command at a time,
network waits included, and guarantees were argued from that reading:
DeleteForever's stamp, MoveNote's neighbours, an activity reported only
after the pass. The hold came from one async fn over &mut self, and no
decision chose it. The revision (r8, r9, a new section) states the rule
every guarantee is to stand on: one transaction. It gives the lane
contract for both bindings, why there is one writer, and the seven
structures rejected.

The sync page gains a trap: nothing in the engine refuses a second
record pass. It names what in the code depends on there being one pass.
The cursor echo and the checkpoint stamp read the cursor inside their
own transactions, so they are not among those things.

Closes D022
```

## Summary

ADR-0038 records the rule the maintainer settled: the owner of the core
(the phone's actor, the browser's worker) serialises storage
transactions, not network waits. It also records the lane contract for
both bindings, and that every guarantee stands on one transaction and
never on "one command at a time, a pull only inside a pass". It gives
the reasons for one writer, lists seven rejected structures, and leaves
the borrow mechanism open. `core/doc/architecture/sync.md` gains the
trap "One record pass is in flight per device, and the engine does not
refuse a second", bound to `pass.rs` and `push.rs`.

## Changes

```yaml
doc/adr/0038-one-rust-core-and-a-shell-per-platform.md:
  revised: gains 2026-09-26
  built_note: line 20 split into three, naming the parked pass and the
    read inside the writing transaction as not built; line 21 untouched
  rationale: r8 (logical), r9 (empirical, the design note as evidence)
  alternatives: seven appended, as drafted
  body: "## One writer, and what it serialises" between The phones and
    Toolchains, with an SD of a keystroke during a parked pass
  Cost accepted, To change, Relations: one paragraph or sentence each
  Revisions: the 2026-09-26 entry, the plan's draft verbatim
core/doc/architecture/sync.md:
  the trap, immediately before "A checkpoint is sealed only in a sync
  that pulled"
```

## Deviations from the plan

Step 6's conditional applied, and it reached further than the plan
expected. **Neither reason the design note gives holds in the code**,
so both are left out:

```yaml
the ack's echo (push.rs record_ack):
  the cursor is read inside the ack's own transaction. After an
  interleaving pull, first_seq != cursor + 1 and the pushed seqs go to
  own_sequences, which is safe: that pull had already retired those rows
  by change id, and finish_pull trims own_sequences
a checkpoint's pulled_through_seq (seal.rs seal_as, via seal_owed,
  fold_queued_into_checkpoints and reseal_after_pull):
  the cursor is read in the transaction that exports the document, so
  no pull can split the stamp from what it stamps
```

Three sentences changed as a result, each one the plan made
unconditional:

- **The trap's first sentence.** The draft said "assumes it is the only
  thing moving the cursor between its pull and its push". The code does
  not assume that, so the sentence says instead that the pass is
  written as the only one in flight, and that what depends on that is
  its bookkeeping, not its cursor reads.
- **The trap's middle paragraph.** It gives the two dependencies the
  code supports: `record_ack` retires its batch from its own list, so a
  row a concurrent pull already retired counts a delta's size twice
  toward the checkpoint rule; and `pass_moved` is cleared at the top of
  each pass. It then says in one sentence why the echo and the stamp are
  not at risk.
- **The ADR's new section.** The draft ended "the ack's echo and a
  checkpoint's pulled position (ADR-0040) rest on it". This becomes
  "what a pass keeps between its steps rests on it". The claim is
  unchanged: the guard belongs to the pass, not to the owner. Only its
  reason was false. ADR-0040 is still linked in the prose, from Cost
  accepted.

The heading, binds and last paragraph of the trap are as drafted. So
are the rest of the revision and the Revisions entry.

## Tests

The whole done gate ran; `40-log.md` has each line's output. It showed
no findings from `cairn adr check`, and `cairn arch check` gave the
baseline's ten unused notices and nothing else. `cairn context` lists
the new trap on `pass.rs` and `push.rs`, and still lists the ADR-0032
trap on `application/sync.rs`. `adr graph` shows the baseline's edges.
`diff --stat` shows exactly the two files. The narration, removed-line
and task-id greps are empty, and the quoted rule is found once. No code
changed, so no suite ran.

## Documentation

- Updated: ADR-0038, and `core/doc/architecture/sync.md` (the trap).
- Left alone, as the Boundaries say: `application-api.md` (its three
  arguments from the hold and the ADR-0032 trap are F151's), the code
  comments, ADR-0032, ADR-0040, ADR-0042, `doc/adr/README.md`,
  `bindings.md`, `mobile/doc`, the design note, and P001.

## Follow-up

- F151: when it parks the record pass, its one-pass guard protects
  `record_ack`'s retire-from-own-list (a delta's size counted twice) and
  `pass_moved`, not the cursor echo or the checkpoint stamp. The design
  note's "the cursor and the ack's echo rule assume only this pass moves
  the cursor" does not match the code.
- Finding: `record_ack` retires rows from the batch it sent, not from
  what is still in the outbox, so a second `retire` of a delta adds its
  size to `deltas_bytes` again. This is harmless while one pass runs,
  but under F151's coalescing it is one guard away from a checkpoint
  sealed early.
- Finding (from the plan): the `doc/adr/README.md` row for 0038
  disagrees with `cairn adr list --table`.

## For the maintainer at accept

Read the Revisions entry (2026-09-26) and the new section "One writer,
and what it serialises", above all its last sentence, which was
reworded. Also read the trap's middle paragraph, which is new wording
rather than the plan's draft.
