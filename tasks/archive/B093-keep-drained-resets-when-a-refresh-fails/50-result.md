# Result — B093

## Commit

```text
fix(sync): keep a reset an open-note refresh could not apply

The refresh after a pass took every reset from the engine and then
stopped at the first open note it could not read, so the resets of the
notes after it were gone: those sessions stayed on a document the fork
discarded, kept answering view numbers drawn on it, and exported
deltas from a version the stored note no longer descends from.

Every open note is now refreshed on its own. A reset note that would
not read keeps its reset in the account until a refresh reads it;
closing the note drops it, since a note opened again is read as
stored. The refresh answers its first failure in id order, and the
strip after it still runs only when the refresh succeeded.

Closes B093
```

Branch `review/B093`, one commit on 947ddda:
`3aaf64e (9591914 rebased onto 5fa5788, mobile-only commit between, no conflict)` (the executor's f5637ef,
rebased and amended by the review; `40-log.md`, "Review").

## Summary

`refresh_open_notes` walks every open note through a per-note
`refresh_open_note`, folds the answers into the first failure in id
order, and keeps the resets it could not apply in a new `Account` field,
`unapplied_resets`, which each refresh extends with the engine's new
resets. A reset leaves the set when it is applied, when its note is
closed (`close_note`), or when no session holds the note after the walk.
`take_reset_records` keeps its drain-all contract; `refresh_after` keeps
its error order and the strip's `and_then`, so one note that fails still
skips the purged-label strip for every open note (the plan's default,
kept).

## Changes

```yaml
core/crates/keepclone-core/src/account.rs:
  the unapplied_resets field; refresh_after's doc says what a failed
  refresh leaves
core/crates/keepclone-core/src/account/notes.rs:
  refresh_open_notes walks every note and keeps a failing note's reset;
  refresh_open_note is one note's refresh; close_note drops a kept reset
core/crates/keepclone-core/tests/support/unreadable_note.rs:
  StoredRows, a second SQLite connection to the account's file that
  flips a note's sync_records.type (at once, or by a trigger on the
  refetch clearing refetch_due) and heals it
core/crates/keepclone-core/tests/account_sync.rs:
  a shell over a file, ResetScene (two open notes a pull resets) and
  the five tests below
core/doc/architecture/application-api.md:
  "A pass or flush refused after its pull…" says what a failed refresh
  leaves (paragraph rewrapped)
core/doc/architecture/sync.md:
  the fork SD's last line notes a kept reset
```

## Tests

- `cd core`, agent2 shared target: `cargo fmt --check`, `cargo clippy
  --all-targets -- -D warnings` and `cargo test` all clean; the gate's
  grep for "took from the engine" and `git status` of the bindings and
  `mobile/packages` answer nothing.
- New, in `account_sync.rs`, each red under its mutation (40-log.md):
  - `a_refresh_failing_on_one_reset_note_still_reopens_the_others`
  - `a_reset_note_that_would_not_read_is_reopened_once_it_reads`
  - `a_pass_whose_refresh_fails_answers_that_failure`
  - `a_reset_the_refresh_applied_is_not_applied_again`
  - `a_note_closed_while_its_reset_waits_opens_as_it_is_stored`
  - `a_note_a_pull_reset_while_it_was_closed_opens_as_it_is_stored`
    (the review's; red when the `retain` after the walk goes)

## Documentation

`application-api.md` and `sync.md` as above; the doc comments on
`refresh_after`, `refresh_open_notes`, `close_note` and the new field.
No message, binding or generated file changed.

## Follow-up

None found beyond the plan's vetoable row: one unreadable note still
skips the purged-label strip for every open note.
