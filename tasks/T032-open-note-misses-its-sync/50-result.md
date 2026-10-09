# Result

## Commit

Committed as `aea760ac` on `fix/T032-open-note-misses-its-sync` (base `69dc4fa2`),
under the lead's permission:

```text
fix(sync): send an open note's edits in the sync that brought them due

A sync read the clock, then brought the open notes due by a second,
later reading, and sealed only what was due by the first. When the
clock ticked between the two, a note being typed missed that sync and
went out with the next one. The pass now hands its own reading to the
step that brings open notes due.

Closes T032
```

## Taken over by the lead's brief

- Status changes: the lead ran `roady task start T032`; this execution
  ran no `roady task` command, including `roady task review`, and
  committed nothing in the store. The lead commits this directory.
- Commit: committed on the task branch in the repository, no push; no
  message is proposed.
- Escalation: goes to the lead as a signal in the report. None arose.

## Summary

Step 7 of a sync pass (`seal_open_records`) read the clock itself, a
moment after the pass's own reading that step 8 (`seal_owed`) filters
by. A 1 ms tick between the two left an open note's `due_at` one past
the filter, so the note waited for the next pass. `seal_open_records`
now takes the pass's `now`. The test clock gained a mode that moves on
after every reading, which is what makes the fault visible to a test.

## Acceptance Criteria

- **Step 7 uses the pass's reading; `seal_open_records` reads no
  clock.** `pass.rs` `refetched` calls `self.seal_open_records(now)?`
  with the `now` it hands to `seal_owed(Some(now), …)`;
  `seal_open_records(&mut self, now: i64)` has no `clock` call in its
  body (the old body's first line `let now = self.clock.now_millis();`
  is gone in the diff against `69dc4fa2`).
- **An open note edited before a sync is sent by that sync on a clock
  that moves on every reading.** New test
  `an_open_notes_edit_goes_out_with_the_pass_that_brought_it_due` in
  `keepclone-sync/tests/cadence.rs`. On the old engine it fails
  (`assertion failed: !server.rows_of(&note_id).is_empty()`, 6 passed,
  1 failed; output in `40-log.md`); with the change, 7 of 7 pass.
- **The page that describes step 7 says which reading it uses.**
  `core/doc/architecture/application-api.md`, trap "Every pass seals
  the note an editor holds open": the paragraph on `sync_pass` now says
  it brings open records due to the pass's own reading, the one the
  seal filters by, and why. The base page has no sentence on a reading.
- **fmt, clippy and test are clean.** See Tests.

## Changes

```yaml
core/crates/keepclone-sync/src/engine.rs:
  seal_open_records takes `now`; its doc comment gains one paragraph
  on whose reading it is. The rest of the comment is untouched (T031).
core/crates/keepclone-sync/src/pass.rs:
  refetched passes its `now` to seal_open_records.
core/crates/keepclone-sync/tests/support/mod.rs:
  ManualClock is a struct of a shared time and a shared tick;
  tick_on_every_reading(millis) makes each reading move the time on.
  The tick starts at 0, so every existing test sees the clock it had.
core/crates/keepclone-sync/tests/cadence.rs:
  the new test.
core/doc/architecture/application-api.md:
  the trap's sentence on the reading, and "So `sync_pass` now
  brings…" reworded to the present (the lead's nit).
```

## Tests

From `core/`:

```text
cargo fmt --check                              clean
cargo clippy --all-targets -- -D warnings      clean (exit 0)
cargo test                                     clean: 1712 passed, 0 failed, 57 ignored (live)
```

From the root: `cairn arch check` — "No findings".

## Documentation

Updated: the application-api.md trap above. Left alone: the step table
in `core/doc/architecture/sync.md` (still true) and pass.rs's module
doc (T031's S11).

## Follow-up

None.

# Noticed
- The trap paragraph before the new sentence (application-api.md about 1266-1272) and seal_open_records's doc still tell history ("only close() brought the date back"); T031's rewrite (reviewer, nit).
