# Result — T084

## Commit

Committed on `fix/T084-check-a-blank-document-before-the-cut` as
22b9660, on base 1856b1a (main after T086; rebased from 2b7ba28, no
conflict):

```text
fix(sync): read a stored row once, not twice to find its cut

The cut check asked Loro for the blob's metadata before asking whether
the document was blank, the one case that needs no answer. For a
snapshot that metadata is a decode of the whole change store, and every
row decode imports into a blank document, so each paid it twice:
45-100 us a row, 3-6% of a typed-in note's decode, 40% of a fresh one,
and a quarter to a half of for_editing's updates import.

The blank check now comes first, in the note's and the map record's
check alike. Import answers the same everywhere: Loro's own import
makes every check the metadata made and leaves a blank document blank.

Closes T084
```

## Summary

`horizon::reaches_cut` and `map_record::cuts_where_this_record_starts`
answer a blank document (an empty version) `Some(true)` before reading
the blob; only a document holding history reads Loro's metadata, and
the mode and start-frontier checks after it are unchanged. Every row
decode (`from_local`, `from_checkpoint`, `MapRecord::from_checkpoint`)
and `for_editing`'s first import go through the blank path.

`Document::import`, `from_local` and `from_checkpoint` answer the same
in every row of the plan's case table, at the base and after (T2).
`reaches_cut`'s own answer changes only for unreadable bytes on a blank
document, `None` to `Some(true)`; Loro's import then refuses them and
the crate answers `MalformedBytes`, with the document still blank.
The tested unreadable rows (garbage, a flipped byte, a truncation) are
all refused at Loro's envelope (magic bytes, xxh32 checksum) before any
decode. Loro's reset of a blank document after a decode that fails
inside a valid envelope (`fast_snapshot.rs:250-254`) is read from the
source only; no test reaches it, since forging the checksum is not
worth a dependency.

## Changes

```yaml
core/crates/keepclone-document/src/loro/horizon.rs:
  reaches_cut: the blank check first, its comment saying why; the
  crate's first #[cfg(test)] module (T1): a blank document answered
  Some(true) for bytes the metadata refuses; one holding history still
  answers None for them
core/crates/keepclone-document/src/loro/map_record.rs:
  cuts_where_this_record_starts: the same reorder; T1's twin
core/crates/keepclone-document/tests/sync_surface.rs:
  T2's note rows no test covered: unreadable rows (garbage, a flipped
  byte, truncated) into a blank document and through from_local; a
  compacted row through from_local; a delta from the start into blank;
  a blank document holding a parked delta; a compacted document given
  its own horizon checkpoint; a document holding history given a full
  row
core/crates/keepclone-document/tests/map_record.rs:
  M2 with the flipped and truncated rows, still blank, then opening a
  good row; M1 with a cut into a blank record
core/doc/architecture/document.md:
  "Loro parks a checkpoint cut after missing history as pending": the
  blank document is answered before the metadata. New trap "Loro's
  blob metadata is a decode of the blob", binding horizon.rs and
  map_record.rs: what the read costs, why skipping it on a blank
  document loses no check, the parked-delta case, and the measurement
```

## Tests

```yaml
cd core && cargo fmt --check: clean
cd core && cargo clippy --all-targets -- -D warnings: clean
cd core && cargo test: 1213 passed, 0 failed, 46 ignored
  (base 1200; +4 unit, +7 sync_surface, +2 map_record). The first run
  failed one timing guard at load 16 and passed alone and on rerun
  (40-log.md)
T1: red at the base and under the mutation "metadata read above the
  blank check" (None vs Some(true), both twins)
T2: green at the base and after; the mutation "Some(true) for every
  document" turns row 8 and M4 red; "the blank check inverted" turns
  rows 2, 5, 7, 8 and M1-M4 red (not 6 and 9, as the plan expected:
  40-log.md)
T3: the cut, horizon, fork, rebuild and reopened_for_editing tests
  pass unchanged
release measurement: before and after in 40-log.md with the load; a
  typed-in row's decode saves 3-6% (45-100 µs), a fresh row about 40%,
  for_editing's full-row updates import a quarter to a half
grep is_empty/decode_import_blob_meta: is_empty first in each file
  (horizon.rs:78 before :81, map_record.rs:269 before :272)
grep -rn decode_import_blob_meta core/crates: horizon.rs and
  map_record.rs only (the call, and T1's assert beside it)
git diff --stat 2b7ba28 -- <the untouched paths>: empty
cairn context horizon.rs: lists "Loro's blob metadata is a decode of
  the blob"
after the review's rebase onto 1856b1a and the two doc fixes:
  cargo fmt --check: clean
  cargo test -p keepclone-document: 421 passed, 0 failed, 0 ignored
  cairn context horizon.rs: both traps listed ("Loro parks a
    checkpoint cut after missing history as pending", "Loro's blob
    metadata is a decode of the blob")
```

No device step: nothing a shell sees changes but time.

## Documentation

`core/doc/architecture/document.md` as above. `doc/toolbox.md` and the
measurement harness are unchanged: the toolbox row already names the
document encoding and how a note is opened as reasons to run it, and
the metadata's share was timed by a scratch probe not kept.

## Follow-up

- **A blank document holding only a parked delta parks a checkpoint
  too** (row 5): Loro will not open a snapshot into it, and our version
  reads it as blank, so the cut check does not catch it either. A
  defect, filed as B143 ("Keep a note whole on a device that reads a
  surviving delta before its checkpoint"); the test and the trap say it
  is pinned as it answers today and that B143 fixes it.
- The non-blank updates read (B118's second import of a compacted row,
  the kept copy's keystroke deltas) stays; T087 holds it.
