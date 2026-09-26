# Result — B143

Branch `fix/B143-surviving-delta-before-checkpoint`, rebased onto
2b5d1bd; tip `114b560`. Six commits, the last carrying `Closes B143`:

```text
114b560 doc(adr): let a waiting delta wait beside its record, not in it
73d10cd doc(sync): say what a waiting row leaves alone, and narrow a claim
796f279 fix(sync): let an older waiting row leave the newest min_write alone
4c32f5a doc(sync): say where a waiting row waits, and why not in the document
e9f761b test(document): pin that a local export leaves out an import still waiting
6b1e8dd fix(sync): keep a delta that waits on its history until its record can take it
```

## Commit

Committed on the branch at the lead's direction; the message of the
change as one commit would read:

```text
fix(sync): keep a delta that waits on its history until its record can take it

A delta another device pushed while a checkpoint was on its way survives
below it in the log, so a device that has not read it yet reads it
first, and its import waits on history the checkpoint carries. The
stored row is Loro's snapshot of what applied, so the waiting delta was
gone by the next row: a fresh device kept residue that parked the
checkpoint and showed a blank note for good, and a device holding the
note, or any account record, lost the edit without a word.

Closes B143
```

## Summary

A pulled row whose import answers pending is kept sealed in a new table,
`sync_waiting`, in the page's transaction, and is imported again in the
same transaction whenever a row of its record applies (pulled, fetched,
or released from the quarantine). The stored document takes what of the
row applied and nothing else; a record of which nothing applied gets no
`sync_records` row. A row imported again leaves `newest_min_write` to
the row that applied, since it is older. A held row that, released,
waits goes to the waiting table rather than holding its checkpoint. The
seal's freeze and the compaction read the waiting table; migration 0006
creates it and drops `sync_records.pending_import`. A waiting row
refused on retry becomes an ordinary quarantine hold with its error
type; a fork or a rebuild drops a record's waiting rows with its other
rows. No wire, backend, message, status or shell change.

Where to look first: `apply.rs` (`Read`, `import_waiting`,
`retry_quarantine`, the tail of `import`), then the two traps.

## Changes

```yaml
core/crates/keepclone-storage/src/migrations.rs:
  0006: CREATE TABLE sync_waiting (seq PK, record_id, client_change_id,
  kind, envelope), its record_id index, DROP COLUMN pending_import
core/crates/keepclone-sync/src/store.rs:
  RecordRow without pending_import; SealedRow; keep_waiting (idempotent
  by seq), waiting_rows_of, is_waiting, stop_waiting; forget_record and
  forget_rows_of take sync_waiting; records_to_compact excludes a record
  with a waiting row; the table list
core/crates/keepclone-sync/src/apply.rs:
  open_and_import answers Read {Applied, Waiting{applied}, Unapplied,
  LetGo, Reset}; import stores nothing for a row of which nothing
  applied, and leaves newest_min_write alone for a row imported again
  (Arriving::waited); apply_pulled keeps a waiting row and retries the
  record's waiting rows after an applied one; import_waiting sweeps
  until a sweep applies nothing; retry_quarantine moves a released row
  that waits into the table; the module doc
core/crates/keepclone-sync/src/seal.rs: frozen reads the waiting table
core/crates/keepclone-sync/src/engine.rs: CheckpointPolicy's doc wording
core/crates/keepclone-document/src/document.rs: ImportOutcome's doc comment
tests:
  keepclone-sync/tests/notes.rs: the two reproductions, three variants
    (two pages, two surviving deltas, a process ending between the
    pages), the AC5 pin (the note owes a compaction while the row
    waits), a waiting row refused on retry, and a surviving delta held
    on arrival (a key epoch not held yet) that waits once released
  keepclone-sync/tests/holds.rs: a waiting row imported again leaves a
    newer writer's claim standing
  keepclone-sync/tests/account_records.rs: a settings key by pull and by
    bootstrap's records:fetch alone
  keepclone-sync/tests/support: FakeServer::answer_only_the_next_pulls;
    Device::with_policy generic; rotated (moved from holds.rs)
  keepclone-document/tests/sync_surface.rs: T084's row 5 renamed and
    reframed; a local export leaves out an import still waiting
  keepclone-storage/tests/storage.rs: the migrated table list
docs:
  core/doc/architecture/document.md, sync.md, storage.md
  doc/adr/0040-notes-sync-as-encrypted-deltas-and-checkpoints.md
```

## Tests

The plan's gate, run on a3cd692 (the round-2 tip before the rebase onto
2b5d1bd; `git diff a3cd692 114b560 -- core` is empty, B145 touched
mobile/ only, so the suite was not re-run on 114b560, as the
coordinator allowed):

```yaml
cargo fmt --check:                        clean
cargo clippy --all-targets -D warnings:   clean
cargo test:                               1226 passed, 0 failed, 46 ignored
                                          (base 1214 + 12 new tests)
cargo test -p keepclone-sync --test notes surviving_delta: 5 passed
                                          (round 1; unchanged since)
grep pending_import:                      migrations.rs:28 (0002), :123 (0006) only
grep sync_waiting migrations.rs:          :115, :122 (0006)
cairn context apply.rs:                   lists "A row waiting on its history is
                                          kept beside the document, never in it"
cairn context loro/document.rs:           lists "A local export leaves out an
                                          import still waiting"
cairn adr check:                          no findings
```

The greps, `cairn context` and `cairn adr check` were re-run on 114b560
with the same answers.

Red at the base, before the fix (full output in `40-log.md`): the fresh
device read `""` against `"list milk jam eggs"`; the device holding the
note read `"list milk more eggs"` against `"... jam"`, nothing
quarantined, no fork; both account-record tests read `size: None`.

Mutations (the log has each output): M1-M4 from round 1, and R1-R3
from the review: a held row that waits kept held fails the held-on-
arrival test ("no note"); `newest_min_write` always overwritten fails
the newer-writer test (no hold); `records_to_compact` ignoring the
waiting table fails the AC5 pin (`BehindCheckpoint`: compacted). The
same-transaction property has no mutation a test can see, and the log
says why. Untested: the fork's and the rebuild's drop of waiting rows
(a leftover would be settled by the refetch as a no-op) and the partly
applied path (`applied && pending`), which no fixture produces.

`live_convergence` (not in the gate, D7): run once in round 1 against
a private stack (`docker compose -p keepclone-b143`, ports 9097/8097,
taken down with `-v` afterwards): 18 passed, 0 failed. It has no row
for this interleaving; it shows that nothing the live rows cover
regressed. Not re-run for round 2.

No device step: nothing a shell shows changes, beyond the note being
whole.

## Documentation

- `core/doc/architecture/document.md`: a trap "A local export leaves out
  an import still waiting" (binds `loro/document.rs`, `apply.rs`); the
  `import` yaml says a local export leaves a pending import out; the
  blank-document paragraph is Loro's behaviour, which the sync layer
  does not meet through a delta of which nothing applied (a row applied
  in part on a blank document is stored, residue and all, and nothing
  pins that case).
- `core/doc/architecture/sync.md`: a trap "A row waiting on its history
  is kept beside the document, never in it" (binds `apply.rs`,
  `store.rs`, `seal.rs`) with the SD, the per-device cost, what a row
  imported again leaves alone, and a released held row that waits; the
  tables (0006, `sync_waiting` in, the column out); the pass's steps 1,
  4 and 8; "A checkpoint is sealed only in a sync that pulled".
- `core/doc/architecture/storage.md`: 0006 in the migration list, and
  that it is the first `DROP COLUMN` (SQLite 3.35).
- ADR-0040: r7 and the body sentence say where a waiting delta waits; a
  Revisions entry dated 2026-09-26 re-derives r7 (a stored document does
  not keep a waiting import). No other ADR's reasoning moves: ADR-0024's
  quarantine is untouched, ADR-0016's durability holds by the page's
  transaction, ADR-0026's read-only row keeps meaning the newest applied
  row. The entry names no task id, on the lead's instruction.

**For the maintainer at accept:** the ADR-0040 revision (r7's new
wording and the Revisions entry) and the two traps.

## Deviations from the plan

- `keepclone-storage/tests/storage.rs`, `tests/support/mod.rs` and
  `tests/holds.rs` changed, none listed: the table list names every
  `sync_` table, the stale-device reproduction needed the phone on
  `FirstRowOnly`, and the held-on-arrival test needed `rotated`.
- The second reproduction's shape: ` more` has to be typed inside the
  horizon; typed before the 99 days, the stale device is behind the
  checkpoint's cut, forks without a copy, and the refetch repairs it, so
  that shape is green at the base.
- Three tests beyond the plan's list: a retried row refused becomes an
  ordinary hold (step 6's claim); a held surviving delta waits once
  released; a waiting row imported again leaves `newest_min_write` alone.
- The `records:fetch` variant refuses the pull after the fetch, since the
  pull re-delivers both rows and would hide the fetch path's loss.
- `ImportOutcome`'s doc comment in `keepclone-document` changed; no code.
- The plan's claim "a stored row is never written from a document
  holding a pending import" holds for a row of which nothing applied; a
  partly applied row keeps its applied part, as the Strategy says.
- A quarantined row that, retried, answers waiting moves to the waiting
  table (the plan did not say).
- `newest_min_write` on a row imported again is left alone, a rule the
  plan did not state (review round 1).

## Follow-up

- B050's re-scope (known): its premise, the `pending_import` column, is
  gone.
- A waiting row whose predecessor was never pushed is permanent and
  invisible (D6): it keeps its note from being checkpointed or compacted
  on this device for good, and on a note only this device writes it lets
  the server's deltas of the note grow without bound. The reviewer
  judges it a malformed-log case, acceptable for version 1, to file.
- The partly applied path (`applied && pending`) and the fork's and
  rebuild's drop of waiting rows have no test.
- A waiting row with no record row is still counted as work received
  (ADR-0032 §4) and its id reaches `take_received_records`, for a record
  the shell cannot read yet.
