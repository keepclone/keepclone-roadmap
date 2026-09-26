# T027 — Result

## Commit

Ten commits on `refactor/T027-index-a-view-projection`, tip
**9b04aae**, over a556344 (T045); the last alone carries the footer:

```text
test(notes): measure a keystroke, a tick and a view as the notes grow
refactor(notes): read every closed note from an index, not a decode
doc(sync): say who fills the note index and who empties it
doc(adr): say that r5 distrusts app-lifecycle triggers
style(notes): format the index and its harness
doc(notes): say what a view costs once it reads the note index
fix(notes): list, count and transfer on a disk too full to fill
test(notes): pin that a note held open through a pull stays out of the index
doc(sync): say a full disk fails no read, and what empties the index
fix(notes): fail a fill on a fault, and with the error the disk gave

  Closes T027
```

## Summary

Every closed note the device holds is read from `note_index`, a table
beside `sync_records` that holds the whole `Note` a row decodes to
(serde JSON) and, in `note_index_addresses`, the picture addresses it
names. The database empties an entry: three triggers on `sync_records`
(insert; a rewrite of `document` whose bytes change; delete) run inside
the writing transaction, so no Rust writer knows the index exists and
none can forget it. Readers fill a missing entry from the row's own
bytes in their own transaction. The note a shell holds open is never
read from or written into the index; its session and the kept copy
answer, as before. A fill the file refuses fails no read: a refusal
that leaves the transaction open is rolled back to a savepoint, and
the listing, the count and the transfer's free are read again without
filling when their transaction fails, which is what a real
`SQLITE_FULL` does (it rolls the whole transaction back). Any other
error writing an entry is a fault and fails the fill.

The effect: a steady keystroke and a tick that moves nothing decode no
note row at any N (were 2N and 6N). A steady Edit is 0.8 ms at one
note, 1.2 ms at 100 (was 21-26), 9-10.5 ms at 1,000 (was 325-454).
10,000 notes miss a frame (114-151 ms, was 3.5-4.9 s) and the cold
fill misses a second (1.5-1.6 s): both follow-ups below.

Where to look: `note_index.rs` (the fill, the walk, the three answers),
migration 0007, and the trap in `storage.md`.

## Changes

```yaml
keepclone-storage/src/migrations.rs:  step 0007: note_index,
  note_index_addresses, three triggers; why the database invalidates
keepclone-document (Cargo.toml, model.rs):  serde derives on Note and
  every type it reaches; behaviour unchanged; Note's comment says a
  shape change needs a step that empties the index
keepclone-sync/src/note_index.rs (new):  the entry, the fill (in a
  savepoint), the walk (listing, addresses named, notes naming an
  address), `walked` (the listing, the count and the free, read again
  without filling when their transaction fails); unit tests for the
  triggers against the real save_record / forget_record (X1), a Note
  using every field (X4), an entry that does not parse (X6), a refused
  entry, a fault writing one, a full file (max_page_count) through
  `walked` and inside a plain transaction, a failing commit
keepclone-sync/src (engine, blobs, fork, apply, transfer, store, pass,
  fetch, error, lib):  the walks read the index; Device and the free's
  Walker carry the open ids; the listing, the count and the transfer's
  free go through `walked`; SyncError::IndexEntry; Freed and NotesNaming
  keep their signatures
keepclone-core/src/account/notes.rs:  notes() over the engine's
  listing, sessions for open ids
keepclone-core/src/application.rs:  project's doc comment only
check.mjs:  SCHEMA_VERSION 5 -> 7 (B143 never moved it to 6; T091)
tests:  application_index.rs (new; C1-C3, X2, X3's oracle, X6, X7, the
  writers W1-W16, a note held open through a pull stays out); storage.rs (a file at step 6 migrates, a cleared file
  keeps the triggers); application_sync.rs and sync attachments.rs per
  X9; application_account.rs's pointer; the harness's three arms
```

## Tests

```yaml
cargo fmt --check:                         clean
cargo clippy --all-targets -D warnings:    clean
cargo test --no-fail-fast (ff70a82):       1293 passed, 0 failed,
                                           49 ignored, 81 binaries
                                           (baseline at 114b560:
                                           1226 / 46)
cargo test -p keepclone-sync -p keepclone-core --no-fail-fast
  (9b04aae, over a556344):                 784 passed, 0 failed,
                                           49 ignored, 43 binaries;
                                           the change since ff70a82 is
                                           note_index.rs's error path
red at the base (7977178):  C1 24 decodes, C2 18, remove-picture 13,
                            keep-copy 8 (want 5); 15 of 17 red
mutations:  each trigger, both insert and delete, the WHEN, the fill's
            write, the open note's entry from the kept copy or its row,
            no savepoint, no retry, every error swallowed, the
            rollback's error returned: each red (40-log.md, round 2; the
            counts are over the index's binaries, not the whole suite)
wasm-pack build --release --target web:    built
check.mjs --browser chromium:              passed, migratedTo 7
release measurement:                       before and after, 40-log.md
```

A timing guard, `a_tick_costs_the_same_late_in_a_session` (T088),
failed once at host load 21 (3.86x) and passed alone three times and in
every full run since; it reads the account in memory with one note,
which this change does not reach.

## Documentation

- `storage.md`: 0007 in the schema list; the trap "A derived table is
  invalidated by the database, never by its writers" (binds
  migrations.rs, note_index.rs, store.rs and model.rs): the triggers,
  who fills, a refused fill failing no read, the open note left out,
  the same file (SQLCipher, ADR-0040 r6), a `Note` shape change needs a
  step that empties the index (an added `Option` parses silently).
- `sync.md`, `attachments.md`, the document and sync slice pages: the
  tables, the walks, the free's walk inside its transaction, the derives.
- `application-api.md`: "What a reprojection costs" rewritten with the
  figures; the owed list carries the Status figure and how it is taken;
  the count and the tick sections say what is built; no T040 or T027
  pointer left.
- ADR-0016 r5's claim reworded ("App-lifecycle triggers"), one hunk, no
  Revisions entry.
- `doc/toolbox.md` and the harness's module doc: the three new arms.

## Follow-up

Findings for the lead to file:

- **An incremental projection.** 10,000 notes miss a frame (steady Edit
  114-151 ms, 0 decodes): each open view parses and projects every
  entry, 44-48 ms a view.
- **A fill in pages.** The cold fill at 10,000 is 1.5-1.6 s.
- **The owed list from `note_index_addresses`** (B107's V2 fold, not
  done here): 2.6 ms of a status at 1,000, 40 ms at 10,000, the same
  per-note parse.
- **A 1,000-note measurement on a phone.** Every figure here is the
  host's.

Recorded, not a finding: a first view over an empty index is a read
that commits a write, 3.8 ms for one note against 0.4-0.6 before.
