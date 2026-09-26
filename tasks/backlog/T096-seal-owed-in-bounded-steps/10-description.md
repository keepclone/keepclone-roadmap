# Seal a large backlog of owed notes in steps a keystroke can pass between

# Abstract

After `F151` a command waits behind one step of a record pass, never
behind the whole pass. One step is still unbounded: the step after the
refetch keeps the account records, seals every owed note, gates them
and builds the push. With 500 owed notes it was 390 ms over the bridge
on the host, the slowest keystroke of the run, where every other
keystroke waited 2 ms. On a phone that is plausibly 1-2 s (not
measured). A person who edited many notes offline and comes back sees
the field stall while that step runs.

# Context

Found in `F151`'s execution (its `50-result.md`, "Findings to file",
`seal_step`: "a large backlog's first seal is one step. Not split
here"). Read on `feat/F151-park-the-record-pass` (tip `2e0e72f8`).

```yaml
core/crates/keepclone-sync/src/pass.rs (F151):
  1-26     the pass in order; 6 keep account records, 7 bring open
           records due, 8 seal what is due, 9 gate, 10 push
  390-404  refetched: keep_account_records, seal_open_records,
           seal_owed(Some(now), Checkpoints::Allowed), gate, then push
           (plan, ...) builds the batch's request; all in one step
  376-386  seal_gate_and_push: the exit flush's seal, the same shape
core/doc/architecture/application-api.md (F151):
  1408-1414 over the bridge: 500 owed notes pushed, Accepted ->
           PassFinished 1391 ms; 338 keystrokes meanwhile, median 2.1
           ms, slowest 390 ms
  1416-1417 "The slowest keystroke is the one that arrived behind the
           step sealing the 500 notes"
taken by: mobile/tool/measure/core_bridge_test.dart (doc/toolbox.md)
```

How a backlog this large arises in version 1: a person edits many
notes while offline, or a device comes back after a long time away.
Each owed note is sealed as a checkpoint or a delta (pass.rs step 8),
so the step's cost grows with the number of owed notes, not with the
bytes sent.

## Shapes (for preparation)

```yaml
seal_in_batches:
  step 8 seals at most K owed notes per step and yields, and the pass
  seals the next K on its next step with no network between. Needs a
  way to take a step with no call (the pass today yields only at a
  call), or a zero-cost "continue" call the actor answers at once
seal_and_push_per_batch:
  seal K, push them, seal the next K on the ack's step. Steps already
  exist around the network. But the pass's push becomes several
  batches, which changes step 10's "one batch" and how a full account
  gates
```

## Open questions

- What K is: a time budget per step (like the transfer's 30 s budget,
  scaled down to a frame) or a count.
- Whether the exit flush (`GoingAway`, `seal_gate_and_push`) is split
  too. It runs as the app leaves, when no keystroke is coming, so
  probably not.
- The phone's figure. `T094` measures keystrokes at 1,000 notes on a
  phone and could take this one too.

# Goal

However many notes are owed, no step of a record pass holds a
keystroke longer than a bound this task states. The bound is set by
what a frame allows on a phone.

# Acceptance Criteria

- A test in the core with a large owed backlog (500 notes or more)
  shows no record-pass step longer than the stated bound on the host,
  and every owed note still sealed and sent by the pass's end.
- The bridge measurement's slowest keystroke behind a 500-note push
  is within the bound, and `application-api.md`'s figures and the
  "slowest keystroke" sentence are updated.
- `pass.rs`'s step list says how step 8 is bounded.
- The core gate in `core/CLAUDE.md` is clean.

# Evidence

- `F151`'s `50-result.md`, "Measurement" and "Findings to file",
  `seal_step`
- `core/crates/keepclone-sync/src/pass.rs:1-26, 376-404`,
  `core/doc/architecture/application-api.md:1408-1417` (F151's branch)
- Depends on `F151`: the stepped pass exists only there
