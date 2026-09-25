# Plan — B143

## Analysis

What a pulled row does today (`core/crates/keepclone-sync/src/apply.rs`):

```text
SD  apply_pulled -> open_and_import -> import, per row, in the page's transaction

  existing row?  yes: from_local(row)        no: RecordDocument::blank
  document.import(bytes)
    Err(..)                      -> quarantine (ADR-0024), fork, rebuild, let go
    Ok{applied, pending}         -> row := to_local() (export_local: Loro's
                                    full snapshot), versions advanced,
                                    pending_import := pending (or false if applied)
```

Three facts, each reproduced in preparation (the description's Evidence):

1. **A stored row does not keep a waiting import.** `export_local` is
   `ExportMode::Snapshot`, which encodes applied changes; Loro's pending
   changes are not in it. Every row of a pull is written back through
   `to_local` before the next row is read (`import` reopens the stored
   row each time), so a delta that answered pending is gone from the
   device by the next row, whether that row is on the same page or not.
2. **A blank document that took a waiting delta will not open a
   checkpoint.** Its version is empty but its arena is not, so Loro's
   `can_reset_with_snapshot` is false and a shallow checkpoint parks
   (T084's row 5). Through the row, the residue survives
   (`from_local` of the 140-byte row still parks it).
3. **A document holding history takes the checkpoint as updates**, which
   carry the pruned predecessors, so it applies and `pending_import`
   clears — without the surviving delta, which the row already dropped.
   The same holds for a `MapRecord`.

`pending_import` is read by `store::records_to_compact` (`store.rs:165`)
and `SealStep::frozen` (`seal.rs:387-394`), both to exclude the record;
nothing reads it to retry. The fork (`fork.rs:47-86`) drops the note's
outbox and quarantine rows (`store::forget_rows_of`), resets it on the
checkpoint and marks it `refetch_due`; the refetch applies the record's
rows in log order into a document that holds the checkpoint, so the
surviving delta applies there. The rebuild of an account record on a cut
(`rebuild.rs`) uses the same `forget_rows_of`.

## Implementation Strategy

**Keep a waiting row beside the document, never in it, and import it
again when its record takes a row.** A row whose import answers pending
goes into a table of its own, `sync_waiting` (its seq, record id, change
id, kind and envelope, sealed as the quarantine keeps it), in the page's
transaction with the cursor, so a killed process loses nothing
(ADR-0016). The stored document takes what of the row applied, if
anything, and nothing else; a record of which nothing has applied gets
no row. Whenever a row of a record applies — pulled, fetched, or
released from the quarantine — that record's waiting rows are imported
again, oldest first, in the same transaction; each that no longer
answers pending leaves the table.

```text
SD  after: a fresh device, dO (s1) then cW (s2), on one page or two

  dO -> blank ⊕ dO: pending, nothing applied
        -> sync_waiting += dO; no record row; cursor past s1  (one txn)
  cW -> no row: blank ⊕ cW -> applied -> row := cW's note
        -> waiting rows of N, oldest first: row ⊕ dO -> applied
        -> sync_waiting -= dO                                 (one txn)
  N: the checkpoint's text and dO's edit; nothing waiting
```

On a device that holds the note, the same: dO waits outside the row,
cW imports as updates, dO is imported again and applies. The second
case, a partly applied row (`applied && pending`), keeps its applied
part in the document and waits for the rest; importing it again is
idempotent for what it already applied.

**What a waiting row is, beside the quarantine.** It is not a hold
(ADR-0024): nothing is wrong with it, and in the ordinary case its
record's checkpoint arrives in the same drain. So it neither holds its
record's later rows behind it nor freezes its outbox (the gate), and it
is not reported. What it does forbid is what `pending_import` forbade:
a checkpoint of the record (the seal's `frozen`) and a compaction, since
this device's state lacks it while the cursor is past it (sync.md, "A
checkpoint is sealed only in a sync that pulled"). A waiting row that,
imported again, is refused (`BehindCheckpoint` — a writer behind the
horizon whose delta happened to sit below the checkpoint, or anything
malformed) becomes an ordinary quarantine hold with that error type,
exactly as it would had it arrived after the checkpoint.

**`pending_import` retires.** With waiting imports never written into a
row, the column can only ever be false; the waiting table is the fact
its two readers asked about. Migration 0006 creates `sync_waiting` and
drops the column.

**The fork and the rebuild drop waiting rows with the record's other
rows** (`forget_rows_of`). The fork's refetch brings the note's rows
again in log order into the reset document, which is what it exists
for; an account record's rebuild on a cut lets go of rows written
before the cut, and a delta waiting below a cut is one.

**Rejected on the way:**

```yaml
server orders a record's checkpoint first (candidate 3):
  kind would get a third use ADR-0040 does not grant; a page ending
  between the two rows needs the cursor to step back or the checkpoint
  served twice; and the core would still drop any import that waits.
  The maintainer settled core first.
fresh document from the checkpoint, then re-apply what the row held
(candidate 2):
  the row holds nothing to re-apply. Once no waiting import reaches a
  row, the checkpoint opens into a truly blank document anyway.
a Loro-side fix in keepclone-document (open the checkpoint, re-import
the document's pending changes):
  Loro offers no export of pending changes, and the row has already
  lost them; the bytes have to be kept by whoever holds the envelope.
the waiting row in sync_quarantine with a new error type:
  every quarantine reader (the inbound freeze, the gate, the status, the
  retry's chain) would need an exception, and a drain interrupted
  between the two rows would show a "set aside" row for an ordinary
  race; a shell word too. See D1.
retry every waiting row at the pass's first step, beside the quarantine:
  only a row of the same record can change its answer; a pass-wide retry
  decodes every waiting record every five seconds for nothing. See D4.
```

## Defaults, open to veto

```yaml
D1 where a waiting row lives:
  default: a table of its own, sync_waiting, envelope kept sealed
  alternative: sync_quarantine with a waiting error type, exempted from
    the inbound freeze and the gate, reported, and worded in mobile/
D2 pending_import:
  default: dropped by migration 0006; seal and compaction read
    sync_waiting. B050, whose premise is that column, is re-scoped after
  alternative: keep the column, maintained as "has waiting rows";
    B050 stays as written
D3 a record of which nothing has applied:
  default: no sync_records row, so a fresh device lists no blank note
    between the delta and its checkpoint
  alternative: a blank row, a blank note in the list until the
    checkpoint lands
D4 when waiting rows are retried:
  default: when a row of the same record applies, in that transaction
  alternative: also at the pass's first step
D5 a fork or a rebuild:
  default: drops the record's waiting rows with its other rows; the
    fork's refetch brings them again
  alternative: import them into the reset note in the same transaction
D6 visibility:
  default: a waiting row is not in the status (it is not a hold)
  alternative: count it as quarantine depth (ADR-0024 §8), with a
    shell word
D7 live_convergence:
  default: no row. The interleaving needs a checkpoint whose push fails
    after its pull, and the live harness has no fault injector; the fake
    server prunes and orders as the backend does, whose own tests pin both
  alternative: a live row through a proxy that fails one push
```

## Files to Modify

```yaml
core/crates/keepclone-storage/src/migrations.rs:
  0006: CREATE TABLE sync_waiting (seq PRIMARY KEY, record_id,
  client_change_id, kind, envelope) with an index on record_id; DROP
  COLUMN sync_records.pending_import. 0001-0005 untouched
core/crates/keepclone-sync/src/store.rs:
  the module's table list; RecordRow without pending_import; the
  waiting row's writes and reads (by record, oldest first; release; any
  for a record); forget_record and forget_rows_of take sync_waiting;
  records_to_compact excludes a record with a waiting row
core/crates/keepclone-sync/src/apply.rs:
  import answers "waiting" for a pending outcome, saving the document
  only when something applied and never creating a row for nothing;
  open_and_import writes the waiting row, and after any applied row
  imports the record's waiting rows again (no recursion); module doc
core/crates/keepclone-sync/src/seal.rs:
  frozen reads the waiting table instead of pending_import
core/crates/keepclone-sync/src/compact.rs:
  only if records_to_compact does not already cover it
core/crates/keepclone-sync/tests/notes.rs:
  the reproductions and the variants (below)
core/crates/keepclone-sync/tests/account_records.rs:
  the account record's surviving delta
core/crates/keepclone-sync/tests/support/fake_server.rs:
  only if the killed-between-pages test needs it: a knob that makes the
  pulls after the first n unreachable. No change to order or pruning
core/crates/keepclone-document/tests/sync_surface.rs:
  T084's row 5 reframed (not a defect: what the sync layer never meets);
  a test that a local export leaves out an import still waiting
core/doc/architecture/document.md: see Documentation
core/doc/architecture/sync.md: see Documentation
core/doc/architecture/storage.md: migration 0006 in the list
doc/adr/0040-notes-sync-as-encrypted-deltas-and-checkpoints.md:
  r7, the sentence in "What the client does differently", a revision
```

## Task Checklist

1. **Baseline** at the branch point: `cargo fmt --check`, `cargo clippy
   --all-targets -- -D warnings`, `cargo test` (counts recorded), and
   `grep -rn pending_import core/crates core/doc doc` (the hits recorded).
2. **Reproduce first** in `keepclone-sync/tests/notes.rs`, red at the
   base for the reason in the description:
   - `a_fresh_device_reads_a_note_whose_surviving_delta_sits_before_its_checkpoint`
     — shape used in preparation: the phone writes `list`, a day later
     ` milk`; 99 days on a tablet catches up; the phone, on
     `AlwaysCheckpoint`, types ` eggs` and settles with pushes answered
     503 (its checkpoint sealed and queued); the tablet types ` jam` and
     settles; the phone's exit flush pushes the checkpoint; a fresh
     device passes. Red: its note reads `""`.
   - `a_device_holding_the_note_keeps_a_surviving_delta_it_read_before_the_checkpoint`
     — a device that pulled after ` milk`, then ` more` from the phone
     (pruned later) before the tablet catches up; red: `list milk more
     eggs`, quarantine empty, no fork.
   Both assert the whole note, equal on every device, nothing
   quarantined, no fork notice.
3. The variants, as tests or as parameters of the two (the executor's
   choice): the delta and the checkpoint on separate pull pages; two
   surviving deltas below one checkpoint (from two devices); the process
   ending after the page that holds the delta, a new engine on the same
   database file passing after; and a record with a waiting row neither
   sealed as a checkpoint nor compacted while it waits, and its local
   edit still pushed as a delta. What each proves is AC3 and AC5.
4. The account record (`tests/account_records.rs`): a key set by a
   device whose delta survives the record's checkpoint reaches a fresh
   device, by pull and by `bootstrap`'s `records:fetch`, which serves
   the log order `currentByRecordIds` does.
5. Migration 0006 and `store.rs`.
6. `apply.rs`: the waiting outcome, the retry after an applied row.
   Claims: a waiting row and the cursor commit together; a stored row is
   never written from a document holding a pending import; a record of
   which nothing applied has no row; a retried row refused becomes an
   ordinary hold with its error type; `apply_pulled` still answers
   `true` for a waiting row (work arrived, ADR-0032 §4).
7. `seal.rs`, and compaction through `records_to_compact`.
8. The document-level tests (AC7).
9. Every test from steps 2-4 green, and T3's set below unchanged.
10. Documentation (below), then the gate.

## Tests that must stay green unchanged

```yaml
keepclone-sync notes.rs:
  a_forked_note_fetches_again_a_delta_its_checkpoint_does_not_hold
  a_delta_pushed_without_pulling_behind_a_checkpoint_is_held_not_forked
  a_note_behind_the_horizon_forks_once_into_a_copy_and_a_notice
  every horizon and compaction test
keepclone-sync: the quarantine, cut and rebuild tests (account_records.rs,
  server_states.rs), untouched in their assertions
keepclone-document: every sync_surface and map_record row but T084's
  row 5, whose assertion stands and whose name and comment change
```

## Documentation

```yaml
core/doc/architecture/document.md:
  a new trap under "The sync surface", binding loro/document.rs and
  keepclone-sync/src/apply.rs: "A local export leaves out an import
  still waiting" — the snapshot encodes applied changes only, and a
  blank document that took one keeps residue that stops a checkpoint
  opening; so the sync layer keeps a waiting row beside the document.
  The paragraph "'Blank' is an empty version..." in "Loro's blob
  metadata is a decode of the blob" loses "a defect ... B143 fixes it"
  and points at the new trap. The ImportOutcome yaml's pending line
  says the caller keeps the bytes
core/doc/architecture/sync.md:
  "The tables": sync_waiting in, pending_import out; the pass's steps
  4, 8 and 12 say "a waiting row" where they say "a pending import";
  "A checkpoint is sealed only in a sync that pulled" likewise; a new
  trap section, "A row waiting on its history is kept beside the
  document, never in it", binding apply.rs, store.rs and seal.rs, with
  the SD above and the device-by-device cost from the description
core/doc/architecture/storage.md: 0006 in "The schema grows through
  one list"
doc/adr/0040: r7 becomes "a delta whose dependency has not arrived
  waits on the device, beside its record, and is imported again when
  the record takes a row" (logical; re-derived, 00-RULES); the body
  sentence "the document keeps it until it does" the same; a Revisions
  entry dated the day it lands, naming B143 and the reason (a stored row
  does not keep a waiting import). No other ADR's reasoning changes:
  ADR-0024's quarantine is untouched, ADR-0016's durability holds by
  the page's transaction, ADR-0001 and ADR-0028 are not reached
```

## Boundaries

- **No backend, wire or fake-server semantics.** `SnapshotsRepository`,
  the pull's order and the pruning stay; the fake server may gain only a
  fault knob, never a change to what it serves.
- **No message, status or shell change.** `status.rs`'s `error_types`
  and `QuarantineDetail`, `keepclone-core`'s application messages and
  `mobile/` are untouched; a waiting row is not reported (D6).
- **The quarantine keeps its semantics.** `retry_quarantine`,
  `store::is_quarantined`, `gate_hold` and the inbound freeze behave as
  today; a row enters `sync_quarantine` from the waiting table only when
  a retry refuses it.
- **`keepclone-document`'s import is not worked around.**
  `LoroDocument::import`, `MapRecord::import`, `ImportOutcome` and
  `horizon::reaches_cut` keep their code and answers; only tests and
  the doc change there.
- **`merge_edit` and the kept copy stay as they are** (`engine.rs`):
  the local path is B050's.
- **Migrations 0001-0005 are never edited** (storage.md).
- **No parked pass.** Design B (F150/F151) is later; this lands inside
  the present apply path, and adds no step to the pass.
- **`fork.rs`'s behaviour is unchanged** but for the waiting rows its
  `forget_rows_of` now drops (D5).

## Definition of done

```sh
cd core && cargo fmt --check                                # clean
cd core && cargo clippy --all-targets -- -D warnings        # clean
cd core && cargo test                                       # all green; base count + the new tests
cd core && cargo test -p keepclone-sync --test notes surviving_delta   # the reproductions, green
grep -rn pending_import core/crates core/doc doc            # migrations.rs only (0002's column, 0006's drop)
grep -rn "sync_waiting" core/crates/keepclone-storage/src/migrations.rs   # 0006
cairn context core/crates/keepclone-sync/src/apply.rs       # lists "A row waiting on its history is kept beside the document, never in it"
cairn context core/crates/keepclone-document/src/loro/document.rs   # lists "A local export leaves out an import still waiting"
cairn adr check                                             # clean after the ADR-0040 revision
```

Step 2's tests are run red at the base and the failure recorded in the
log with its output. No live run (D7); no device step: nothing a shell
shows changes but that the note is whole.

## Risks

- **A partly applied row.** Loro answering `applied && pending`: the
  row's applied part is saved and the row waits; if a later import of it
  answered `pending: false` while part of it were still missing, the
  row would leave the table incomplete. The several-deltas variant is
  what would show it.
- **Residue in a saved row.** With a row saved only when something
  applied, a device holding a partly applied foreign change and meeting
  a shallow checkpoint it cannot reach answers `BehindCut` and forks,
  losing nothing it owes (no copy when it owes nothing). A fork notice
  in any of the new tests would show it.
- **Retry cost.** Each waiting row is imported again with one decode of
  its record's row; rare, and bounded by the rows below one checkpoint.
- **`DROP COLUMN`** needs SQLite 3.35 at run time, and 0006 is the
  first migration to use it. `cargo test` proves the host's bundled
  SQLite (libsqlite3-sys 0.38); no gate line runs a migration on wasm,
  where `sqlite-wasm-rs` 0.5.5 compiles SQLite 3.53.0 (read from its
  `sqlite3.h` in preparation). A version bump below 3.35 is what would
  break it.
- **The open note's kept copy** is keyed by the row's bytes, so a retry
  that writes the row re-decodes it by construction (sync.md); nothing
  to invalidate.
