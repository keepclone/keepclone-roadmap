# Record that the actor serialises storage transactions, not network waits

# Abstract

ADR-0038 puts one core behind messages: on the phone an actor thread
(the session is `!Send`), in the browser a worker. Its API is served one
command at a time. That was read as "one command at a time, network
waits included", and the reading was then relied on:
`DeleteForever` and `MoveNote` argue from "one command at a time with a
pull only inside `SyncPass`" (`application-api.md`, "Why each shape is
the shape it is"), and the trap "The activity is reported after the
pass, not during it" records a regression from the Dart client as the
price of "a serialized command API". No record says why a pass should
hold the core across a wait, and none does: the hold is an accident of
one `async fn` over `&mut self` and a `block_on` per envelope.

# Context

The maintainer settled on 2026-09-26 (the design note
`doc/design-notes/2026-09-26-sync-off-the-command-path.md`, "Settled
with the maintainer, 2026-09-26", `5_founding_rule`) that the founding
rule goes into an ADR-0038 revision **before any Phase 1 code** (F150):

```yaml
founding_rule: >-
  the actor serialises storage transactions, not network waits. A
  network wait is not a step and holds nothing. No guarantee may be
  argued from "one command at a time, a pull only inside a pass";
  every guarantee stands on one transaction.
lane_contract, for both bindings (the flutter actor, the web worker):
  ordered:    commands answered in send order (edits, carets, reads)
  io_class:   SyncPass, TransferPass, Devices, RevokeDevice,
              AttachmentBytes: parked at the network; a pass answers
              "accepted" and its outcome comes on a PassFinished event;
              nothing in the ordered lane queues behind them
  one_writer: one database connection everywhere
never:        two connections, a persistent command queue, shell-side
              batching of edits, OS background sync (ADR-0021 stands)
```

**Why a revision.** The maintainer's rule (`doc/adr/00-RULES.md`): a
revision records a change in reasoning. This is one: r4 and r5 stand
as written, but what "served by messages" was taken to guarantee
changes, and the guarantees argued from the old reading must be
re-founded.

Three record changes, and where each lands:

```yaml
ADR-0038:  the revision above (this task), with the lane contract as
           r5's rule read forward for both bindings
ADR-0032:  the trap "The activity is reported after the pass, not during
           it" (core/doc/architecture/application-api.md) is DELETED,
           not reworded, once events per step land. DEFERRED to F151:
           it stays true of the code until then, so this task leaves it
ADR-0040:  a trap "one pass in flight" under it (the cursor echo reads
           first_seq == cursor + 1; r12's pulled_through_seq needs no
           other pull between a pass's pull and its seal): this task.
           The guarantee is the guard's, not the actor's
```

What this task does not do: re-argue `DeleteForever`, `PurgeLabel`,
`MoveNote` and `refresh_after` in code, in their code comments or in
their doc paragraphs. Those sentences stay true while the pass is not
parked, and "one transaction" is literal only once each read sits in
the transaction that writes, which is F151's code change (its third
criterion). This task records the rule they will be re-founded on.
P001 is read and not changed: it says nothing of serialisation.

# Goal

Before F150 writes any code, ADR-0038 says that the actor serialises
storage transactions and not network waits, with the lane contract for
both bindings, and "one pass in flight" is a trap under ADR-0040.

# Acceptance Criteria

- ADR-0038 carries a revision, per `doc/adr/00-RULES.md` and
  `doc/adr/schema.yml`, recording the founding rule and the lane
  contract for the phone's actor and the browser's worker, with its
  reason: the reading that was relied on, and why it was an accident.
- The revision says in so many words that no guarantee may be argued
  from "one command at a time, a pull only inside a pass", and that
  every guarantee stands on one transaction; it names the reads that
  rule re-founds (`DeleteForever`'s stamp, `PurgeLabel`'s label,
  `MoveNote`'s neighbours).
- It lists the rejected structures, a reason each (two connections, a
  sync thread, two database files, a persistent command queue, shell
  batching, OS background sync), and why one writer: the browser's
  exclusive storage handle and ADR-0016's edit-and-dirty-mark in one
  transaction.
- It names the mechanism as not settled: the borrow released at every
  await, or the pass as a state machine.
- No added line of the record says "now", "used to", "no longer" or a
  task id; the frontend/ and Dart-client sentences are untouched.
- A trap "one pass in flight" sits on the core's sync page under
  ADR-0040, binding `pass.rs` and `push.rs`; `cairn context` on both
  lists it.
- The ADR-0032 trap and `application-api.md` are left in place; F151
  carries both (it says so from creation).
- `cairn adr check` is clean; `cairn arch check` shows nothing beyond
  its baseline.

# Evidence

- The design note `doc/design-notes/2026-09-26-sync-off-the-command-path.md`
  ("The question", "Why B", "Settled with the maintainer, 2026-09-26",
  "Outcome") and the maintainer's decisions of 2026-09-26
- The design report behind it: "The direct answer first" and "Decide,
  or escalate" (ADR-0038 revised; ADR-0032 and ADR-0040 not revised, a
  trap each)
- `core/bindings/flutter/src/actor.rs` `serve` (`block_on` per
  envelope); `core/crates/keepclone-sync/src/pass.rs` (`async fn
  pass(&mut self)`)
- `core/doc/architecture/application-api.md`: "Why each shape is the
  shape it is"; "The activity is reported after the pass, not during it"
