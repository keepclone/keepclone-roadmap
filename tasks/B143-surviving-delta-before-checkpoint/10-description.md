# Keep a note whole on a device that reads a surviving delta before its checkpoint

# Abstract

ADR-0040 lets a delta survive a checkpoint when another device pushed it
between the writer's pull and the checkpoint push, so that delta sits
*below* the checkpoint in the log, and every device that has not pulled
it yet reads it first. Its dependencies were pruned with the checkpoint,
so its import answers pending — and the core then loses it: a stored row
is Loro's full snapshot, which does not carry an import still waiting
on a dependency, so the row written after the import no longer holds the
delta. What that costs depends on the device:

- **a device with no row of the record** (a fresh one): the waiting
  delta leaves residue in the document that stops Loro opening the
  checkpoint that follows, so the note stays **blank for good**;
- **a device that holds the record** (behind, within the horizon): the
  checkpoint imports, the note looks whole and `pending_import` clears,
  and the surviving delta's edit is **silently missing**;
- **an account record** meets the same loss as the second case.

Keep never shows a new phone an empty note, nor an old one a note
missing an edit it synced. This task keeps the waiting row on the
device, beside the document rather than in it, and imports it again once
its record has taken the row it waits for.

# Context

```text
SD  seq order on the server, a device that has not pulled the note since d2

  writer W        other device O          server log for N
  pull  (to s0)                           ... d1 d2 (<= s0)
                  push delta dO  ------>  dO at s1 > s0
  seal checkpoint cW (pulled_through s0)
  push cW  --------------------------->   cW at s2 > s1
                                          prune: d1 d2 go (<= s0)
                                          dO stays (s1 > s0)

  device F: pull  ->  dO (s1), then cW (s2), in one page or two
    dO: import answers pending; the row is written from the document,
        and Loro's snapshot leaves the waiting delta out
    cW: fresh F  -> parked too (arena residue, empty version): blank
        stale F  -> imports; pending_import cleared; dO's edit missing
```

- **The server's order.** The pull serves a record's rows by `seq`
  (`SnapshotsRepository.after`), and the rebuild of named records
  (`currentByRecordIds`) says in its own comment that a surviving delta
  "sits before the checkpoint" and is applied "in log order". The pull
  serves only a record's newest checkpoint, so no older checkpoint comes
  first.
- **The row drops a waiting import.** `apply.rs` writes the record's row
  from the document after every import (`to_local` = `export_local`,
  Loro's full snapshot), with `pending_import` set from the outcome. The
  snapshot encodes applied changes only; reopened with `from_local`, the
  row takes the waiting delta's predecessor and still lacks the delta.
  ADR-0040's r7 ("waits in the document") does not hold for a stored
  row.
- **Why a blank row then parks the checkpoint.** The reopened row has an
  empty version but a non-empty arena, so Loro's
  `can_reset_with_snapshot` is false and a shallow checkpoint is taken
  in as updates it cannot place: `Ok { applied: false, pending: true }`
  (T084's row 5, pinned in `sync_surface.rs`).
- **Nothing recovers.** `pending_import`'s two readers, compaction
  (`records_to_compact`) and the seal (`frozen`), only exclude the row,
  and on the stale device the flag is cleared by the checkpoint's
  import. No pull re-delivers the delta.
- **The fork path already copes.** A device behind the horizon resets
  the note to the checkpoint and fetches its rows again
  (`fork::behind_horizon`, `refetch_due`); the refetch delivers the
  surviving delta into a document that holds the checkpoint, and it
  applies (`a_forked_note_fetches_again_a_delta_its_checkpoint_does_not_hold`).
- **Related, not the same.** B050 is a *local* edit's pending outcome
  unread in `merge_edit`; its premise is the `pending_import` column this
  task retires, so it needs re-scoping once this lands.

## Decided in preparation

- **The fix is the core's: keep the waiting row, and import it again
  after its record takes a row** (the description's first candidate).
  The second candidate, re-applying "what the row held" over a fresh
  document, rests on the row holding the delta, which it does not; once
  a waiting import is never written into a row, the checkpoint opens
  into a truly blank document and the second candidate has nothing left
  to do. The third, the server ordering a record's checkpoint first,
  gives `kind` a third use ADR-0040 does not grant, breaks the seq
  cursor's page boundary, and leaves the core losing any import that
  waits; the maintainer settled core first.
- **No wire, backend, message or shell change.** A waiting row is not a
  quarantine hold and is not reported.
- The defaults the plan marks "open to veto" (where the waiting row
  lives, retiring `pending_import`, no row for a record of which nothing
  applied) are the plan's.

# Goal

A device that reads a record's surviving delta before the record's
checkpoint ends up with the whole record — the checkpoint's content and
the delta's edit — whatever it held before, whatever pages the two rows
came in, and across a process killed between them; and nothing on it
claims a record is settled while a row of it is still waiting.

# Acceptance Criteria

1. **Reproduced first, end to end.** A `keepclone-sync` test drives the
   fake server through the interleaving above (a checkpoint sealed with
   its push refused, another device's delta pushed, the checkpoint's
   push landing after it and pruning at its `pulled_through_seq`); a
   fresh device then passes. At the base it holds the note with no
   text, and fails on that assertion.
2. A second test does the same for a device holding the note from before
   the pruned rows: at the base its note lacks the surviving delta's
   edit, with nothing quarantined and no fork.
3. After the fix both devices read the whole note, equal to the writer's
   and the other device's, with nothing quarantined, no fork notice, and
   the record again one this device may checkpoint (nothing of it left
   waiting); and the same holds when the delta and the
   checkpoint come on separate pull pages, when several surviving deltas
   precede one checkpoint, and when the process ends after the page
   holding the delta and a new engine on the same database passes.
4. An account record's surviving delta reaches a fresh device the same
   way (at the base the key it set is missing).
5. A record with a waiting row is neither checkpointed nor compacted by
   this device until the row applies, and the row does not hold its
   record's later rows behind it or its outbox.
6. The existing fork refetch
   (`a_forked_note_fetches_again_a_delta_its_checkpoint_does_not_hold`)
   and the held-not-forked delta
   (`a_delta_pushed_without_pulling_behind_a_checkpoint_is_held_not_forked`)
   pass unchanged.
7. T084's `a_blank_document_holding_a_waiting_delta_parks_a_checkpoint_too`
   no longer says it pins a defect: it pins Loro's behaviour the sync
   layer now never meets, and a document-level test pins that a local
   export leaves out an import still waiting.
8. `core/doc/architecture/` carries the surprise where a row is written
   (a stored row does not keep a waiting import), and ADR-0040's r7 says
   where a waiting delta waits.

# Evidence

At main `b4eb290`:

- `doc/adr/0040-notes-sync-as-encrypted-deltas-and-checkpoints.md:261-263`
  — a delta pushed between a writer's pull and its checkpoint "sits
  above the position and survives"; `:60-65` r7, "waits in the document".
- `backend/src/main/kotlin/com/keepclone/backend/sync/SnapshotsRepository.kt:179-192`
  — the pull, `order by s.seq`, superseded checkpoints left out;
  `:195-199` the rebuild's comment.
- `core/crates/keepclone-sync/src/apply.rs:301-306` — no row, so
  `RecordDocument::blank`; `:335` the row written from the document
  whatever the outcome; `:342-346` `pending_import` from the outcome.
- `core/crates/keepclone-document/src/loro/document.rs:694-701` —
  `export_local` is `ExportMode::Snapshot`, `from_local` a blank
  document's import of it; loro-internal 1.16.0 `oplog.rs:186`
  (`is_empty` needs `arena.can_import_snapshot`) and `loro.rs:523`
  (`can_reset_with_snapshot`).
- `core/crates/keepclone-sync/src/store.rs:165` and
  `core/crates/keepclone-sync/src/seal.rs:392` — the only readers of
  `pending_import`; both exclude, neither retries.
- `core/crates/keepclone-sync/tests/support/fake_server.rs:1020-1059` —
  the fake prunes at `pulled_through_seq` and serves only the newest
  checkpoint, as the backend does.

Reproduced in preparation (throwaway tests, run and reverted):

```yaml
keepclone-sync, fake server, rows of the note: [1 checkpoint, 3 delta, 4 checkpoint]
  fresh device, one page:       text "" (writer and tablet: "list milk eggs jam")
  fresh device, a second pass:  text ""
  fresh device, page size 1:    text ""
  device holding the note from before the pruned rows:
    text "list milk more eggs" (the others: "... jam"), quarantine empty,
    no fork notice
keepclone-document, the delta waiting, through export_local/from_local:
  blank + delta, then the checkpoint:        applied false, pending true, no lines
  the same row, then the full predecessor:   applied, text without the delta
  in memory (no row between), same imports:  text with the delta
  checkpoint first, then the delta:          applied, text whole
  a document holding history + delta, row, checkpoint:
                                             applied, pending false, delta missing
MapRecord, the same through a row:           checkpoint applied, the delta's key missing
```
