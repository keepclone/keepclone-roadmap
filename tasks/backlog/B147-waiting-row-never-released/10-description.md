# Stop a waiting row whose history never comes holding its note for good

# Abstract

Since `B143`, a pulled row whose import waits on history this device
does not hold is kept sealed in `sync_waiting` and imported again
whenever a row of its record applies. Nothing else ever releases it,
and nothing reports it. If the history it waits on was never pushed,
the row waits for good: this device never checkpoints or compacts the
note again, and on a note only this device writes, the server's
deltas of it grow without bound. The only producer found is a
malformed log. Accepted for version 1 at B143's review; this task
decides and builds what happens to such a row.

# Context

Found in `B143`'s review, 2026-09-26 (its plan's D6 default: "a
waiting row is not in the status (it is not a hold)").

## What holds, and what it costs

```yaml
the_ordinary_case: >-
  a delta that survived below its checkpoint is read first, waits,
  and the checkpoint one row later releases it, usually in the same
  drain (core/doc/architecture/sync.md, "A row waiting on its history
  is kept beside the document, never in it")
the_stuck_case: >-
  the delta's predecessor is in no row the server holds or will hold,
  so no row of the record ever supplies it
what_it_forbids: >-
  a checkpoint of the record and a compaction (seal.rs frozen and
  store.rs records_to_compact read the waiting table), for as long as
  the row stays
single_writer_note: >-
  no other device checkpoints it either, so every edit is one more
  delta the server keeps, without bound
visibility: >-
  none: not a hold, not in the status, not on the sync screen
```

## What produces it

Known facts: a well-formed log cannot. A delta is pushed after the
history it was written on, and a checkpoint lets go only of what its
writer had pulled, so whatever a surviving delta waits on is carried
by a later checkpoint of the same record. A row waits for good only if
that is broken: a client that pushed a delta whose predecessor it
never pushed, or a server that pruned what no checkpoint covers.
Neither is known to happen; neither is ruled out by anything the core
checks.

## Possible fixes (not decided)

- **Age out and quarantine.** A row waiting past some bound (time, or
  a number of applied rows of its record that did not release it)
  moves to `sync_quarantine` with an error type of its own, so the
  status carries it as a hold (ADR-0024) and the sync screen can say
  it. The quarantine then holds what the waiting table held, so the
  freeze on the checkpoint stays; what changes is that it is seen and
  reportable. Whether the checkpoint freeze should be lifted for such
  a row (accepting that the device's state lacks the delta) is part of
  this fork.
- **A server-side check.** The backend refuses a push, or a prune,
  that would leave a delta whose history no row carries. The server
  cannot read content (ADR-0001), so it can only reason over what it
  stores in the clear (seqs, kinds, `pulled_through`); whether that is
  enough to catch the malformed case is open.

## Open questions

- Can a test produce the stuck row through the fake server (a delta
  pushed with its predecessor withheld)? That is the reproduction
  either fix needs.
- Which fix, or both: the device-side one makes it visible, the
  server-side one prevents it. The maintainer's call.
- If it quarantines: what bound, what the error type is called, and
  what the sync screen says (ADR-0032's broken axis, local severity).

## Neighbour

`B143`'s Follow-up also notes that a waiting row with no record row is
counted as work received (ADR-0032 §4) and its id reaches
`take_received_records` for a record the shell cannot read yet. That
is the same row seen from the status; a fix here should say whether
it changes.

# Goal

A row that waits on history which will never come stops holding its
note silently: it is either made visible and bounded on the device, or
prevented from arising, as the maintainer chooses.

# Acceptance Criteria

- A test produces a waiting row whose predecessor the log never
  carries, red against the chosen remedy at the base.
- The chosen remedy holds under that test: the row no longer waits
  unseen for good (quarantined with its own error type and in the
  status, or refused before it can exist).
- The ordinary case is unchanged: `B143`'s surviving-delta tests stay
  green, and a row released by its checkpoint in the same drain is
  never quarantined.
- `core/doc/architecture/sync.md`'s trap says what becomes of a row
  whose history never comes.
- `cd core && cargo test` is clean; a backend change, if chosen, runs
  `./gradlew test` too.

# Evidence

- `B143`'s `50-result.md`, Follow-up; its `30-plan.md` D6
- `core/doc/architecture/sync.md`, "A row waiting on its history is
  kept beside the document, never in it" ("It is not a hold")
- `core/crates/keepclone-sync/src/apply.rs` (`import_waiting`),
  `store.rs` (`keep_waiting`, `records_to_compact`), `seal.rs`
  (`frozen`)
- ADR-0040 r7 (where a waiting delta waits), ADR-0024 (the quarantine),
  ADR-0001 (what the server may read)
