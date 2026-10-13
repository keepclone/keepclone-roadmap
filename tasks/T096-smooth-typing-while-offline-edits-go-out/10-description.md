# Keep typing smooth while many offline edits are sent

# Abstract

A person who edited many notes offline and comes back sees typing stall,
because the step that prepares all waiting notes for sending (encrypting
each and building the upload) runs in one go, and no keystroke is
handled until it ends. With 500 notes waiting it took 390 ms on a
development computer, the slowest keystroke of the run, where the others
waited about 2 ms; a phone was not measured. The task splits it into
steps a keystroke can be handled between.

# Context

Found in `F151`'s execution (its `50-result.md`, "Findings to file",
`seal_step`: "a large backlog's first seal is one step. Not split
here"). F151 is done; the stepped pass is on `main`. Line numbers below
are from `main` at `0119513b`.

```yaml
core/crates/keepclone-sync/src/pass.rs:
  1-33     the pass in order; 6 keep account records, 7 bring open
           records due, 8 seal what is due, 9 gate, 10 push, 12 compact
  420-434  refetched: keep_account_records, seal_open_records,
           seal_owed(Some(now), Checkpoints::Allowed), gate, then push
           builds the batch's request; all in one step
  438-447  push_done: compact_idle_notes, in the step that took the ack
core/crates/keepclone-sync/src/compact.rs:21-46
           compacts every note whose checkpoint the push stored, in one
           transaction: in the bridge run, 500 new notes went up as
           checkpoints, so this step decodes 500 notes too
core/doc/architecture/application-api.md:
  2147-2152 over the bridge: 500 owed notes pushed, Accepted ->
           PassFinished 1391 ms; 338 keystrokes meanwhile, median 2.1
           ms, slowest 390 ms (F151's result adds: mean 4.0)
  2155-2156 "The slowest keystroke is the one that arrived behind the
           step sealing the 500 notes"
taken by: mobile/tool/measure/core_bridge_test.dart (doc/toolbox.md)
```

How a backlog this large arises: a person edits many notes while
offline, or a device comes back after a long time away. Offline, a pass
ends at its first call, before the seal, so owed edits pile up unsealed;
the first pass that reaches the server seals them all. Each owed note is
sealed as a checkpoint or a delta (step 8), so the step's cost grows with
the number of owed notes, not with the bytes sent. The mean of 4.0 ms
against a median of 2.1 ms leaves about 250 ms of waiting besides the
slowest keystroke: the compaction of the 500 notes in the ack's step is
the likely second long step.

Decided (in preparation, open to veto in `30-plan.md`):

- **The seal and the compaction run in pieces, with no network between
  two pieces; the push stays one batch.** A piece ends after 10 records,
  or once 8 ms have passed on the engine's clock, whichever comes first,
  and always after at least one record. Sealing and pushing per batch
  was rejected: it changes the one-batch push, the echo rule and the
  full account's fold for a cost the measured case does not need.
- **What the pass seals is fixed when its sealing starts.** A note
  edited between two pieces, before its own, goes out with the edit. A
  note edited after its piece goes out as it was packed, and the edit
  goes in the next pass. Nothing is lost either way.
- **The exit flush and the account's opening are not split.** Both are
  driven to their end inside one command (`Background` or `GoingAway`,
  `OpenAccount`), which holds the core across their network waits as
  well, when nobody is typing; a split seal changes nothing a keystroke
  sees there.
- **The bound is one frame at 60 Hz, 16.7 ms, measured on the host.**
  `T094` measured the Galaxy S23 at the host's speed on the core's
  paths, so no phone run is needed.
- **The bound covers the pass's own work, measured in memory** (V14,
  the lead's decision in execution, open to veto). On a file SQLite's
  automatic checkpoint and the log's emptying at the pass's end add 15
  to 35 ms to two or three steps; that is `B232`, a storage change for
  every write and outside this task.
- **The gate, the push's request and its ack still grow with the
  backlog**, since the push stays one batch. They are measured at 500
  notes and are not split here.

# Goal

With 500 notes owed, no step of a record pass holds a keystroke longer
than one frame at 60 Hz (16.7 ms) by its own work (V14). The seal and the compaction no longer
grow with the number of notes owed.

# Acceptance Criteria

- With 500 owed notes, no step of a record pass takes longer than
  16.7 ms of its own work on the development host in a release build,
  measured on a database held in memory. The same pass on a file is
  measured and recorded with its cause (V14, `B232`). Every owed note
  is on the server, and compacted, by the pass's end.
- Over the bridge, the slowest keystroke while 500 owed notes are pushed
  is measured on the host, release library, and recorded beside its
  cause: what is over 16.7 ms is the notes file's checkpoint (V14,
  `B232`), not a step of the pass.
- A keystroke sent while the pass is sealing is answered before the
  next piece. A note edited before its piece goes out with the edit in
  this pass; one edited after its piece goes out as packed, and the
  edit reaches the other device in the next pass.
- A pass whose seal and compaction each fit in one piece takes the
  same steps it takes today.
- `pass.rs`'s step list and `sync.md`'s pass say how steps 8 and 12 are
  bounded; `application-api.md`'s figures and its "slowest keystroke"
  sentence are updated, and say what still grows with the backlog.
- The core gate in `core/CLAUDE.md` is clean.

# Evidence

- `F151`'s `50-result.md`, "Measurement" and "Findings to file",
  `seal_step`
- `core/crates/keepclone-sync/src/pass.rs:1-33, 420-447`,
  `core/crates/keepclone-sync/src/compact.rs:21-46`,
  `core/crates/keepclone-sync/src/apply.rs:650-669` (an ack that stores
  a checkpoint marks the note `compact_due`),
  `core/doc/architecture/application-api.md:2126-2156` (`main`)
- `T094`'s `50-result.md`: the S23 runs a steady Edit and a first view
  at the host's speed
