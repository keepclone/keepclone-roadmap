# Result — B143

Branch `fix/B143-surviving-delta-before-checkpoint`, rebased onto
63f37ef; tip `e66ac75`. Four commits, the last carrying `Closes B143`:

```text
e66ac75 doc(adr): let a waiting delta wait beside its record, not in it
a47254b doc(sync): say where a waiting row waits, and why not in the document
f2da2f0 test(document): pin that a local export leaves out an import still waiting
f65de20 fix(sync): keep a delta that waits on its history until its record can take it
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
`sync_records` row. The seal's freeze and the compaction read the
waiting table; migration 0006 creates it and drops
`sync_records.pending_import`. A waiting row refused on retry becomes an
ordinary quarantine hold with its error type; a fork or a rebuild drops
a record's waiting rows with its other rows. No wire, backend, message,
status or shell change.

Where to look first: `apply.rs` (`Read`, `import_waiting`, the tail of
`import`), then the two traps.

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
  applied; apply_pulled keeps a waiting row and retries the record's
  waiting rows after an applied one; retry_quarantine moves a released
  row that waits into the table; the module doc
core/crates/keepclone-sync/src/seal.rs: frozen reads the waiting table
core/crates/keepclone-sync/src/engine.rs: CheckpointPolicy's doc wording
core/crates/keepclone-document/src/document.rs: ImportOutcome's doc comment
tests:
  keepclone-sync/tests/notes.rs: the two reproductions, three variants
    (two pages, two surviving deltas, a process ending between the
    pages), the AC5 pin, and a waiting row refused on retry
  keepclone-sync/tests/account_records.rs: a settings key by pull and by
    bootstrap's records:fetch alone
  keepclone-sync/tests/support: FakeServer::answer_only_the_next_pulls;
    Device::with_policy generic
  keepclone-document/tests/sync_surface.rs: T084's row 5 renamed and
    reframed; a local export leaves out an import still waiting
  keepclone-storage/tests/storage.rs: the migrated table list
docs:
  core/doc/architecture/document.md, sync.md, storage.md
  doc/adr/0040-notes-sync-as-encrypted-deltas-and-checkpoints.md
```

## Tests

The plan's gate, run from the rebased tip `e66ac75`:

```yaml
cargo fmt --check:                        clean
cargo clippy --all-targets -D warnings:   clean
cargo test:                               1224 passed, 0 failed, 46 ignored
                                          (base 1214 + 10 new tests)
cargo test -p keepclone-sync --test notes surviving_delta: 5 passed
grep pending_import:                      migrations.rs:28 (0002), :123 (0006) only
grep sync_waiting migrations.rs:          :115, :122 (0006)
cairn context apply.rs:                   lists "A row waiting on its history is
                                          kept beside the document, never in it"
cairn context loro/document.rs:           lists "A local export leaves out an
                                          import still waiting"
cairn adr check:                          no findings
```

Red at the base, before the fix (full output in `40-log.md`): the fresh
device read `""` against `"list milk jam eggs"`; the device holding the
note read `"list milk more eggs"` against `"... jam"`, nothing
quarantined, no fork; both account-record tests read `size: None`.
Mutations M1-M4 each fail the tests the task's lead named (the log);
the same-transaction property has no mutation a test can see, and the
log says why.

`live_convergence` (not in the gate, D7): run once against a private
stack (`docker compose -p keepclone-b143`, ports 9097/8097, taken down
with `-v` afterwards): 18 passed, 0 failed. It has no row for this
interleaving; it shows that nothing the live rows cover regressed.

No device step: nothing a shell shows changes, beyond the note being
whole.

## Documentation

- `core/doc/architecture/document.md`: a trap "A local export leaves out
  an import still waiting" (binds `loro/document.rs`, `apply.rs`); the
  `import` yaml says a local export leaves a pending import out; the
  blank-document paragraph is Loro's behaviour the sync layer never
  meets, not a defect.
- `core/doc/architecture/sync.md`: a trap "A row waiting on its history
  is kept beside the document, never in it" (binds `apply.rs`,
  `store.rs`, `seal.rs`) with the SD and the per-device cost; the tables
  (0006, `sync_waiting` in, the column out); the pass's steps 1, 4 and
  8; "A checkpoint is sealed only in a sync that pulled".
- `core/doc/architecture/storage.md`: 0006 in the migration list, and
  that it is the first `DROP COLUMN` (SQLite 3.35).
- ADR-0040: r7 and the body sentence say where a waiting delta waits; a
  Revisions entry dated 2026-09-26 re-derives r7 (a stored document does
  not keep a waiting import). No other ADR's reasoning moves: ADR-0024's
  quarantine is untouched, ADR-0016's durability holds by the page's
  transaction. The entry names no task id, on the lead's instruction.

**For the maintainer at accept:** the ADR-0040 revision (r7's new
wording and the Revisions entry) and the two traps.

## Deviations from the plan

- `keepclone-storage/tests/storage.rs` and `tests/support/mod.rs`
  changed, neither listed: the table list names every `sync_` table,
  and the stale-device reproduction needed the phone on `FirstRowOnly`.
- The second reproduction's shape: ` more` has to be typed inside the
  horizon; typed before the 99 days, the stale device is behind the
  checkpoint's cut, forks without a copy, and the refetch repairs it, so
  that shape is green at the base.
- One extra test, for step 6's claim that a retried row refused becomes
  an ordinary hold.
- The `records:fetch` variant refuses the pull after the fetch, since the
  pull re-delivers both rows and would hide the fetch path's loss.
- `ImportOutcome`'s doc comment in `keepclone-document` changed; no code.
- The plan's claim "a stored row is never written from a document
  holding a pending import" holds for a row of which nothing applied; a
  partly applied row keeps its applied part, as the Strategy says. No
  fixture produces a partly applied row, so that path is untested.
- A quarantined row that, retried, answers waiting moves to the waiting
  table (the plan did not say).

## Follow-up

- B050's re-scope (known): its premise, the `pending_import` column, is
  gone.
- A waiting row that never settles (its predecessor never pushed) is
  invisible (D6) and keeps its note from being checkpointed or compacted
  on this device for good; nothing reports it.
- A retried older waiting row overwrites `newest_min_write`, which then
  names the row applied last rather than the newest row.
- The partly applied path (`applied && pending`) has no test; no
  fixture produces one.
- A waiting row with no record row is still counted as work received
  (ADR-0032 §4) and its id reaches `take_received_records`, for a record
  the shell cannot read yet.
