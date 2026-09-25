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
  (Review round 1 corrected the echo half of this; see below.)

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

## Review round 1 (on c8aa4b5): the echo does rest on one pass

The step 6 reading of the echo checked only one order: the other pass's
pull lands before the ack. The reverse order breaks the echo:

```yaml
1: pass B reads the cursor c (pass.rs:243) and awaits its page (:244)
2: pass A's ack reads first_seq == c + 1, steps the cursor to last
   without extending own_sequences, and retires the outbox rows
   (push.rs:172-187)
3: B's page, asked for from c, carries A's rows. They are not in
   own_sequences (apply.rs:99) and have no outbox row (apply.rs:102),
   so they go through open_and_import as foreign work (apply.rs:106-125)
   and are counted in received and received_records (pass.rs:315-327)
```

The comment at push.rs:184-185, "Contiguous with the cursor: nothing
interleaved", states the assumption. The dead end was checking
interleavings where the other pull commits first. A pull that has been
sent but has not landed is invisible to a cursor read inside a
transaction.

Changes made on the reviewer's findings:

```yaml
trap: the echo is restored as a reason. The two bookkeeping reasons
  stay. The false sentence "what depends on that is its bookkeeping,
  not its reads of the cursor" is replaced. A new sentence says
  own_sequences, received_records and pulled_to_end (read by the
  transfer pass) are engine state that any second pass shares. The
  pulled_through_seq drop stays.
ADR-0038 section, last sentence of paragraph 3: "the ack's echo and
  what a pass keeps between its steps rest on it"
ADR-0038 section, paragraph 2: network-bound commands are parked and
  answered outside the ordered lane; only a pass answers accepted and
  reports its end as an event. No API shape is claimed for Devices,
  RevokeDevice or AttachmentBytes
Revisions entry: no past tense about the code. It withdraws the
  reading, the hold is the shape of one async fn over &mut self, and
  each guarantee stands on one transaction instead. It is one line
  shorter than before
r9: "already" dropped; pass.rs and push.rs cited in the claim, since
  the schema's evidence field is one path and it keeps the design note
ADR-0040: the new ADR section does not link it. It ties to ADR-0040
  through the trap only; the Cost accepted link predates this task
```

Amended into one commit, with `Closes D022` on the tip.

## Done gate, at 63f37ef

```yaml
cairn adr check: "no findings"
cairn arch check: "10 findings (unused)"; nothing else once the ten
  unused notices are filtered out
cairn context pass.rs push.rs: the new trap listed on both (2 hits)
cairn context core/crates/keepclone-core/src/application/sync.rs:
  "The activity is reported after the pass, not during it"
cairn adr graph ADR-0038: refines 0009/0010/0020/0021, supersedes
  0022/0037, derives_from P001, depends_on - (the baseline's)
git diff --stat b4eb290: "2 files changed, 182 insertions(+), 2 deletions(-)"
added lines, now|used to|no longer|anymore: nothing
removed lines other than revised: and built_note's line 20: nothing
added lines, a task id: nothing
grep -c the rule in quotes: 2 (the section and the Revisions entry)
added lines, ran|held|were|was: three hits, none about the code
  ("were sent", "was accepted", "was taken to guarantee")
pre-commit hook: adr check "no findings" twice; arch check the ten
  unused notices
```

## Lead, before accept
- The lead amended the tip in agent1 (4f6c347 -> 63f37ef): the Revisions sentence "The hold is the shape of one async fn" became "the shape a pass takes when written as one async fn over &mut self" so it outlives F151; r9 line rewrapped to 80 columns. `cairn adr check`: no findings; `cairn arch check`: the baseline 10 unused notices.
