# Keep a note whole on a device that reads a surviving delta before its checkpoint

# Abstract

ADR-0040 lets a delta survive a checkpoint when another device pushed it
between the writer's pull and the checkpoint push, so that delta sits
*below* the checkpoint in the log. A device that has never held the note
reads the log in seq order and meets the delta first. Its dependencies
were pruned with the checkpoint, so the core parks it in a blank
document; the horizon checkpoint that arrives next is then parked as
well, and the note stays blank for good: nothing retries a parked import.
Keep does not show an empty note on a new phone; this must not either.

# Context

The sequence, for a note whose history reaches past the horizon:

```text
SD  seq order on the server, a device that has never held note N

  writer W        other device O          server log for N
  pull  (to s0)                           ... d1 d2 (<= s0)
                  push delta dO  ------>  dO at s1 > s0
  seal checkpoint cW (pulled_through s0)
  push cW  --------------------------->   cW at s2 > s1
                                          prune: d1 d2 go (<= s0)
                                          dO stays (s1 > s0)

  fresh device F: pull from 0  ->  dO (s1), then cW (s2)
    dO into RecordDocument::blank   -> Ok{applied:false, pending:true}
                                       row saved, pending_import = true
    cW into from_local(row)         -> Ok{applied:false, pending:true}
                                       (empty version vector, non-empty
                                        arena: Loro will not reset the
                                        document from the snapshot)
    N: 0 lines; nothing reads pending_import to recover
```

- **The server's order.** The pull serves a record's rows by `seq`
  (`SnapshotsRepository.after`), and the rebuild of named records
  (`currentByRecordIds`) says in its own comment that a surviving delta
  "sits before the checkpoint" and that log order "is the order the rows
  are applied in, exactly as a pull delivers them".
- **The core's import.** A record the device has no row for is imported
  into `RecordDocument::blank`; the row is saved whatever the outcome,
  with `pending_import` set from `outcome.pending`.
- **Why the checkpoint parks too.** The row reopened by `from_local` has
  an empty version vector but a non-empty change arena (the parked
  delta), so Loro's `can_reset_with_snapshot` is false and the shallow
  checkpoint is imported as updates it cannot place:
  `Ok { applied: false, pending: true }`. Re-importing the delta after
  that still answers pending.
- **Nothing recovers.** `pending_import` has two readers, both of which
  only *exclude* the row: compaction (`records_to_compact`) and the seal
  (`frozen`). Neither retries, and no pull re-delivers either row.
- **Scope.** Notes whose history is older than the horizon, because only
  their checkpoints are shallow. Account records' checkpoints are full
  snapshots, and a `cuts_history` push keeps the cut checkpoint as the
  record's only row, so neither meets this.
- **Related, not the same.** B050 is a *local* edit's pending outcome
  going unread in `merge_edit`; this is a remote import whose pending
  outcome is read and stored correctly, and then never acted on.
- **T084 pins the current answer.** T084 (in review) adds
  `a_blank_document_holding_a_waiting_delta_parks_a_checkpoint_too` to
  `core/crates/keepclone-document/tests/sync_surface.rs` (its log's row
  5), asserting the parked outcome "as it answers". This task's fix flips
  that assertion, hence the dependency: it has to land after T084.

Found by T084's review on 2026-09-25 with a document-level probe (below);
not yet reproduced through `keepclone-sync` and its fake server.

## Open questions

- **Which fix.** Listed, not decided:

  | Option | Where | For | Against |
  | --- | --- | --- | --- |
  | Retry pending imports when a checkpoint for the record arrives: apply the checkpoint first, then the parked delta | core | Local to the importer; covers any order a server hands out | Needs the parked bytes kept somewhere other than the arena that blocks the reset |
  | Import a checkpoint into a fresh blank document and re-apply what the row held on top | core | Removes the blocked reset directly | Must not drop a row's genuinely applied local state; only valid while nothing was applied |
  | The server orders a record's checkpoint before the deltas that survive it | backend (+ core unchanged) | The device never sees the bad order | Moves an ordering rule into a blind server; the pull cursor is a seq, so a reordered page must still advance it honestly; a device that already parked a delta is not repaired |

- **Existing devices.** Does a device that already holds the note ever hit
  this (a parked delta whose predecessors it lacks, then a checkpoint)?
  The reported path is a device with no row; the fix should say whether
  the same reset block applies to a stale row.

# Goal

A device that reads a note's surviving delta before the note's horizon
checkpoint ends up with the whole note — the checkpoint's content and the
delta's edit — and `pending_import` clear, whatever order the server's
log hands the rows in.

# Acceptance Criteria

1. **Reproduced first, end to end.** A `keepclone-sync` test drives the
   fake server through an interleaved push — writer pulls, a second
   device pushes a delta, the writer pushes its horizon checkpoint and the
   server prunes — then a fresh device pulls and, before the fix, holds
   the note with no lines and `pending_import` set. It fails on the base
   for the reason above, not another.
2. The same test, after the fix, reads the whole note (checkpoint content
   plus the surviving delta's edit) and the row's `pending_import` is
   clear, so it is again eligible for compaction and the seal.
3. A rebuild through `currentByRecordIds`' order (the fake server's
   equivalent) lands the same note.
4. T084's `a_blank_document_holding_a_waiting_delta_parks_a_checkpoint_too`
   is flipped to assert the note is whole, or replaced by a test naming
   the fixed behaviour.
5. If the server-order option is chosen: a backend test pins that a
   record's checkpoint is served before the deltas that survive it, the
   pull cursor still never passes an unseen row (B001), and ADR-0040's
   Retention section says so.
6. `core/doc/architecture/` carries the surprise where the import is
   described: a shallow checkpoint does not reset a document whose arena
   holds a parked change.

# Evidence

At main `2b7ba28`:

- `doc/adr/0040-notes-sync-as-encrypted-deltas-and-checkpoints.md:260-263`
  — "A delta another device pushed between a writer's pull and its
  checkpoint sits above the position and survives."
- `backend/src/main/kotlin/com/keepclone/backend/sync/SnapshotsRepository.kt:179-192`
  — the pull: `order by s.seq`; `:195-199` — the rebuild's comment: a
  surviving delta "sits before the checkpoint", applied "in log order".
- `core/crates/keepclone-sync/src/apply.rs:303-307` — no row, so
  `RecordDocument::blank`; `:335` the row stored from the document
  whatever the outcome; `:342-346` `pending_import` set from
  `outcome.pending`.
- `core/crates/keepclone-document/src/loro/document.rs:699-701` —
  `from_local` opens the stored bytes; `:707-724` `import` reports
  `pending: status.pending.is_some()` and `applied` from `status.success`.
- `core/crates/keepclone-sync/src/store.rs:165` and
  `core/crates/keepclone-sync/src/seal.rs:392` — the only readers of
  `pending_import`; both exclude, neither retries.
- `core/crates/keepclone-sync/tests/support/fake_server.rs:1012-1044` —
  the fake prunes at `pulled_through_seq` as the backend does, so the
  interleaving is reproducible there.
- T084's review probe (`T084-review-probe.rs`, a `keepclone-document`
  test file in that review's scratch space, not in the repository),
  `probe_parked_delta_through_storage_then_checkpoint`:
  1. `aged_note`: laptop types at day 0; phone types at day 10 and 60;
     laptop catches up (its version is `laptop_saw`); phone types at day
     100.
  2. `waiting` = the phone's delta since `laptop_saw` (the surviving
     delta); `checkpoint` = the phone's checkpoint at a horizon of day 50.
  3. `waiting` into `LoroDocument::blank` — parked; exported with
     `export_local` and reopened with `from_local`: version still empty.
  4. `checkpoint` into the reopened document — parked
     (`Ok { applied: false, pending: true }`), 0 lines.
  5. `waiting` again — still pending; no text.
  The second probe (`..._in_memory_then_garbage_then_checkpoint`) feeds
  garbage, a bit-flipped row and then the phone's full `export_local`
  row to a blank document holding the parked delta, in memory; it is the
  contrast for the shallow case (the scope above rests on the review's
  reading of it, which this task's first test should confirm).
