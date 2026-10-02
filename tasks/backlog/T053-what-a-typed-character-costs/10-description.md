# Find out what a typed character really costs the account

# Abstract

A character typed in a row adds 2.67 bytes to the stored note, and one
typed at scattered places adds 9.23, where about one byte was expected.
A note's stored form is sent to the server whole from time to time, so a
note edited over a long time carries the history of how it was typed,
not only what it says. Nobody knows yet whether that is the fixed cost
of the note format or something that can be reduced.

# Context

```yaml
core/crates/keepclone-sync/tests/editor_write_cost.rs:382-397
  what_a_typed_character_adds_to_the_stored_note, ignored by default;
  typed_characters() at :414 and Grown::per_character() at :405-408
core/crates/keepclone-document
  the document's encoding - Loro's run-length-encoded op log - is where
  the cost lives; T024's write-path work did not change it
```

`T024` measured it while proving what a keystroke waits for, and the
maintainer asked for the number to be followed up. The write path is
now fast; the growth is the encoding's.

The consequence is not on the device: it is `ADR-0040`'s checkpoints.
A note's stored state is pushed whole every so often, and a note edited
over a long time carries the history of how it was typed, not only what
it says. Nothing yet says whether that is a fixed cost of the CRDT, a
compaction that is not being run, or a horizon that is not reaching
far enough.

This task is about bytes. The time a keystroke's snapshot export takes,
which `B118`'s plan pointed here as "the store's snapshot export
residual", is `T085`'s (2026-09-25).

# Goal

It is known what the growth is made of, and whether anything reduces it.

# Acceptance Criteria

- The measurement is broken down: how much is the op log, how much the
  ids and how much the container overhead, for both the sequential and
  the scattered case.
- What the horizon and the compaction already remove is measured on the
  same notes, so the steady-state figure is separated from the growth.
- The conclusion is written where the next reader looks —
  `core/doc/architecture/document.md` or `sync.md` — whether or not
  anything changes.
- Any change keeps `cd core && cargo test` clean and re-runs the
  measurement.

# Evidence

- `T024`'s `50-result.md` Follow-up — the maintainer asked for this
- `core/crates/keepclone-sync/tests/editor_write_cost.rs:382-414`
- `doc/toolbox.md` — the row that says how to run the measurement
- `ADR-0040` — why the stored state reaches the server at all
