# Stop a downloaded change waiting forever for history that never comes

# Abstract

A change downloaded from the server that builds on history the server no
longer has waits on the device for good, and nothing says so: the note
lacks that change (or never appears on a new device), Delete forever on
it is refused and the note comes back each time, and the server keeps
every later change to it until the change's writer condenses it. This
app's own writes cannot cause it; another client, the server's purge
call or a server restored from an older backup can. The fix makes such a
change a problem the sync screen names, instead of a wait nobody sees.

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

## Found at 80e25787

```yaml
reproduction: exists. The fake server's inject stores a delta whose
  predecessor was never pushed; two tests already do it and pin
  today's behaviour (notes.rs
  a_row_waiting_on_its_history_neither_checkpoints_nor_compacts_its_note,
  deletes.rs a_delete_over_a_row_waiting_below_an_applied_one_is_refused)
what_produces_it:
  - a client other than this app pushing such a delta (the server
    cannot tell: it never reads content)
  - POST /sync/snapshots:purge naming a delta no checkpoint covers:
    the server keeps the endpoint (ADR-0016) and the core never calls it
  - a server restored from an older backup (B163): a delta written
    after the restore on history the restore lost
  this core's own writes cannot (a checkpoint lets go only of what its
  writer pulled, and is never sealed while a row waits or is held)
well_formed_bound: after a pull that drains the log, and the refetch
  after it, no row of a well-formed log still waits. A delta waits
  because a checkpoint's compaction took its predecessor, and that
  checkpoint was stored in the same transaction, above the delta, so
  the drain has read it. A row still waiting then is stuck, unless a
  row of its record is held in the quarantine (it may be the one that
  carries the history)
```

What the person sees today, on every device that read the row except
its writer:

- the note lacks that change, and every later change its writer builds
  on it; the sync screen says everything is synced;
- on a device that held nothing of the note, a note none of whose rows
  can apply never appears;
- Delete forever on that note is refused by the server and the note
  comes back, every time: the delete names a seq below the waiting row
  (B182), and the fetch brings the row back to wait again. B187's
  planned gate counts only quarantined rows, so it would not catch it;
- the note is never checkpointed or trimmed here, so its rows on the
  server grow with every edit until its writer checkpoints it.

## Open questions

- **Which remedy** — a product call, put to the maintainer. Seen from
  the person's side:
  - **A, set the note aside and stop it syncing** (ADR-0024 as
    written; ADR-0040 r7 already says such a row "is quarantined"):
    the sync screen names the note and says to report it; Delete
    forever says why it cannot (B187); but this device's edits to the
    note stay on this device until the missing history arrives, which
    may be never, on every device that read the row.
  - **B, set it aside and keep the note syncing** (recommended): the
    same report and the same Delete forever answer; edits keep going
    out as they do today; only the full copy (checkpoint) and the
    trimming stay off for that note, as today. ADR-0024's outbound
    freeze exists for checkpoints (its r3); a delta lets the server
    delete nothing. ADR-0024 gains a revision for this one error type.
  - **C, leave it**: cancel, and say in the trap that only another
    client, the purge endpoint or a restore produces it.
  A server-side check is not an option on its own: the server cannot
  tell a dangling delta from content it never reads (ADR-0001); and
  closing the purge endpoint changes ADR-0016 and the wire.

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
