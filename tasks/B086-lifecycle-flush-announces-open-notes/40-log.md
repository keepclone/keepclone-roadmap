# B086 log

## Baseline (branch cut at d9e1a58, before the first edit)

```yaml
cargo fmt --check: clean
cargo clippy --all-targets -D warnings: clean
cargo test: all green
generated-files status: prints nothing
grep -c "self.changed_notes(" sync.rs: 1
```

## Red first, against d9e1a58's code

```yaml
going_to_the_background_announces_the_open_note_the_flush_moved: FAILED
  (no NoteChanged among the flush's events)
going_away_announces_the_open_note_the_flush_moved: FAILED (same)
the_pass_after_a_flush_does_not_announce_its_change_again: FAILED
  (the next pass announced the flush's change)
a_note_a_flush_reset_forgets_what_was_counted_against_it: FAILED
  "the operation was not refused: Edited { changed: true, .. }" —
  the old view was rebased and written, silently
a_flush_that_moved_no_open_note_announces_none: green by design (the
  base raised none); its red is under its mutation below
```

## Mutations, each on the fixed code, each reverted

```yaml
- mutation: delete `events.extend(self.changed_notes(..))` in `flushed`
  red: both announce tests, the_pass_after_a_flush_..., and
       a_note_a_flush_reset_forgets_what_was_counted_against_it
- mutation: move that call after `self.restate()`
  red: going_to_the_background_... and going_away_... at the order
       assert (events read ViewChanged, StatusChanged, NoteChanged —
       so the status really moves on this fixture; not vacuous)
- mutation: in shell_lifecycle, on GoingAway return reproject + restate
            without `flushed()` (the call gated on Background only)
  red: going_away_announces_the_open_note_the_flush_moved only
- mutation: in `flushed`, drain via changed_notes but raise NoteChanged
            for every id `open_note_ids()` answers
  red: a_flush_that_moved_no_open_note_announces_none
- mutation: account/notes.rs take_changed_open_notes clones the marks
            instead of `std::mem::take` (raise without draining)
  red: the_pass_after_a_flush_does_not_announce_its_change_again
```

## Notes

- A flush pulls only when the last pull is older than HORIZON less the
  exit margin (90 - 30 = 60 days); the application_sync fixtures move
  the clock 61 days, and the no-move test asserts a ViewChanged so it
  cannot pass on a flush that pulled nothing (plan risk 1).
- The reset test reuses application_view's fork fixture: its arrange
  and assert moved into two helpers shared by the pass and the flush
  variants, so the fixture exists once.
- Deviation: the plan's doc line names "no notices, arrivals or
  labels". `LabelsChanged` does not exist at d9e1a58 (F142 is ready,
  not landed), so application-api.md and the code comment name only
  notices and arrivals; the test pins that a flush raises nothing but
  ViewChanged, NoteChanged and StatusChanged, which covers a
  LabelsChanged if F142 adds one to a flush by mistake.
