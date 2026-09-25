# Log: D022

## Baseline, at b4eb290 (branch doc/D022-actor-serialises-transactions-not-waits)

```yaml
cairn adr check:  "no findings"
cairn arch check: "10 findings (unused)" — the ten may_depend_on notices
                  of application (4), bindings-flutter, bindings-wasm,
                  playground, sync (3)
cairn context pass.rs: six traps, the plan's count
cairn context push.rs: four traps
cairn context core/crates/keepclone-core/src/application/sync.rs:
  lists "The activity is reported after the pass, not during it"
cairn adr graph ADR-0038:
  refines:      ADR-0009, ADR-0010, ADR-0020, ADR-0021
  supersedes:   ADR-0022, ADR-0037
  derives_from: P001
  depends_on:   -
```

## Step 6: the design note's two reasons do not hold in the code

The plan's trap draft and the new ADR section both said that the ack's
echo and a checkpoint's `pulled_through_seq` rest on one pass in flight.
Reading the code does not support either reason:

```yaml
echo (push.rs record_ack):
  the cursor is read inside the ack's own transaction, not carried from
  the pass's pull. An interleaving pull that passed the pushed rows
  retired them by change id (apply.rs apply_pulled) and moved the
  cursor, so first_seq != cursor + 1 and the seqs go to own_sequences,
  which finish_pull trims to those past the cursor. A pull that stopped
  at first_seq - 1 makes the step correct. apply_page takes
  max(cursor, next). Safe either way.
stamp (seal.rs seal_owed, fold_queued_into_checkpoints,
       reseal_after_pull):
  the cursor is read in the transaction that exports the document, so
  pulled_through_seq and the document agree; no pull can split them.
  A checkpoint left waiting in the outbox while a later pull moves the
  cursor carries a position that is too low, which is safe (ADR-0040 r12
  refuses a position that is too low and the pass retries).
```

The code does rely on one pass in flight, but in its bookkeeping:

```yaml
push.rs record_ack: retires every row of the batch it sent from its
  in-memory list. A row another pass's pull had already retired (the
  change-id branch of apply_pulled) goes through apply.rs retire a
  second time, and a delta's size is added to deltas_bytes twice, which
  fires TailAsLargeAsCheckpoint early
pass.rs: pass_moved is cleared at the top of sync_pass and of the exit
  flush, so a second pass would wipe the first pass's count
```

Plan corrected (a fact that turned out false, per the skill; the plan's
Risks named this case "the trap keeps the rule and drops the reason"):

- the trap: the first sentence no longer claims that the pass assumes it
  is the only thing moving the cursor. The middle paragraph gives the two
  reasons the code supports and says in one sentence that the cursor
  reads are not what rests on the rule. The heading, binds and last
  paragraph are as drafted.
- ADR-0038's new section: "the ack's echo and a checkpoint's pulled
  position (ADR-0040) rest on it" becomes "what a pass keeps between
  its steps rests on it". The draft's claim (the guard is the pass's,
  not the owner's) stays; only its false reason is swapped out.
  ADR-0040 is still linked in the prose, from `## Cost accepted`.

## Two lines kept intact in the diff

The Relations and To change sentences were first appended to the end
of an existing line, which put that line into the removed-lines gate.
Each now starts on a line of its own. The paragraph is the same when
rendered, and the existing lines stay byte for byte.

## Done gate, at c8aa4b5

```yaml
cairn adr check: "no findings"
cairn arch check: "10 findings (unused)"; nothing else once the ten
  unused notices are filtered out, the same as the baseline
cairn context pass.rs push.rs: both list "One record pass is in flight
  per device, and the engine does not refuse a second"
cairn context core/crates/keepclone-core/src/application/sync.rs: still
  lists "The activity is reported after the pass, not during it"
cairn adr graph ADR-0038: refines ADR-0009/0010/0020/0021, supersedes
  ADR-0022/0037, derives_from P001, depends_on - (the baseline's)
git diff --stat b4eb290: "2 files changed, 176 insertions(+), 2 deletions(-)"
  (core/doc/architecture/sync.md, doc/adr/0038-...)
added lines, now|used to|no longer|anymore: nothing
removed lines other than revised: and built_note's line 20: nothing
added lines, a task id: nothing
grep -c the rule in quotes: 1
pre-commit hook: adr check "no findings" twice; arch check the ten
  unused notices
```
