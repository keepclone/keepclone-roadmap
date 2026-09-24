# Result — B109

## Commit

```text
fix(sync): stop a keystroke costing more the longer its note stays open

After every writing command the status counts the pictures not on this
device, and that count decoded every note row. The open note's row
keeps every change since its last compaction, and Loro's decode costs
per change held, so each keystroke cost about 2 us more than the one
before it. The count now reads the open note from the copy the
engine keeps for its keystrokes, under the same byte compare, and
decodes every other row as before.

Closes B109
```

## Summary

`blobs::not_on_device` reads the note the engine's kept copy describes
from that copy (in place: it never takes, keeps or decodes into it) and
decodes every other note row as before. On the one-note setup a
keystroke now costs 0.91 ms at the start of a session and 1.13 ms after
1,600 (ratio 1.24, slope 0.13 us a keystroke, the store's snapshot
export); before, 1.1-1.4 ms and 4.1-4.7 ms. With 20 other notes the
growth is gone (5.69 -> 5.75 ms) and the constant stays: that is T040's
and T027's.

Where to look: `engine.rs` `KeptDocuments::note_describing` and
`attachments_not_on_device`; `blobs.rs` `not_on_device` and
`addresses_named_reading_kept`. `free_unnamed`,
`addresses_by_note_recency`, `queue_deletes_of_note`,
`write_note_removing_blob`, `merge_edit`, the seal and compaction are
untouched; no schema, no cache, no message change.

**For the maintainer's veto: the guard times the count, not the whole
keystroke.** The facade in debug is 44 s and not red (1.97); the
account level with the edit included is red (3.56) but cannot go
green, because in debug `Account::edit_note` alone doubles over the
session (2.0; release 1.42), which is the snapshot export the
Boundaries leave standing. The guard keeps k = 2 on A0's note and
asserts on the count after each keystroke: red 4.89 at e511e93, green
1.02-1.10 after, 8 s in debug. It prints the edit's ratio beside it.

## Changes

```yaml
core/crates/keepclone-sync/src/engine.rs:
  KeptDocuments::note_describing, a read of the slot that leaves it in
  place; attachments_not_on_device hands the slot to the count
core/crates/keepclone-sync/src/blobs.rs:
  not_on_device takes the slot; addresses_named_reading_kept reads the
  described note from it and decodes the rest
core/crates/keepclone-core/tests/keystroke_over_a_session.rs (new):
  the three ignored measurements, and the guard
core/crates/keepclone-core/tests/application_sync.rs:
  a note held open counted across a pull, a keystroke, a pass and a
  transfer, through the application
core/crates/keepclone-sync/tests/attachments.rs:
  a pull into a note held open counted before its next edit, on the
  engine: the test that fails if the byte compare goes; and a closed
  note counted beside a note held open, the test that fails if only
  the kept copy is read
core/doc/architecture/application-api.md:
  under the status, the trap "The count of pictures not on this device
  reads the open note from the kept copy", binding status.rs, blobs.rs
  and engine.rs, with the figures
core/doc/architecture/sync.md:     the kept copy's second reader
core/doc/architecture/attachments.md: the count's entry, one line
doc/toolbox.md:                    the measurement's row
```

## Tests

```yaml
cargo fmt --check:                         clean
cargo clippy --all-targets -- -D warnings: clean
cargo test:  1097 passed, 0 failed, 42 ignored
             (baseline 1093 / 39: +4 tests, +3 ignored)
the guard at e511e93:  red, the count 4.89x
the byte compare mutated out:  the sync test fails (0, 1) vs (1, 1)
other rows skipped:  the closed-note test fails 0 vs 1
release measurement after:  40-log.md, "execution"; A0 1.24, A 1.01
```

## Documentation

The trap and the figures in `application-api.md`; one paragraph in
`sync.md`, one line in `attachments.md`, the toolbox row. T043's
description carries the measured HoldCaret figure and stays open.
`storage.md`'s keystroke figures are about a single operation and are
left alone.

## Follow-up

- Arm C: a close and reopen without a compaction keeps the growth
  (0.8 us/ks; the Note read 205 -> 412 us). A reopened session reads the
  grown history. Candidate task.
- H6: a pass grows 17.6 -> 25.0 ms over the session and the first
  keystroke after it costs 10-13 ms (the plan files it apart).
- The store's snapshot export, 0.11-0.16 us/ks: recorded, not fixed.
