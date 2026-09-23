# B089 result

## Commit

```text
fix(sync): tell an open editor what a pass pulled before it failed

A pass or exit flush that pulled and then ended in an error (an
unexpected status at the push, an unreadable answer, a local fault)
returned before the open notes were refreshed and raised no event: the
stored note moved while the editor, its view log and the list did not.
A pulled reset left the editor accepting view numbers of a discarded
document, and a pulled purge left the note open.

The account refreshes the open notes whatever the engine answered and
reports the engine's error first. A refused pass or flush still replies
Refused and raises the views, the open notes and the status through the
helper a flush uses; it enters no activity and raises no notices.

Closes B089
```

## Summary

Only the `Err` endings of a pass skipped `refresh_open_notes`; every
`Break` already returned `Ok`. `Account::{bootstrap, sync_pass,
flush_on_exit}` run the engine, refresh the open notes on either
answer, and return the engine's error ahead of the refresh's. The
application's `pass` `Err` arm and the lifecycle flush raise the same
events on a refusal as a flush does on success — views, open notes,
status — through one helper, `pulled()` (B086's `flushed()`, renamed
because it serves both). No `record_pass` on `Err`; no message,
binding or engine change.

## Changes

- `core/crates/keepclone-core/src/account.rs`: the three passes go
  through `refresh_after`, which refreshes whatever the engine answered.
- `core/crates/keepclone-core/src/application.rs`: `pass`'s `Err` arm
  raises `pulled()`; its doc says what a refused pass raises and earns.
- `core/crates/keepclone-core/src/application/sync.rs`: `flushed()` is
  `pulled()`, shared; the flush's empty `Refused` arm is gone.
- `core/crates/keepclone-core/tests/application_sync.rs`: the refused
  pass section (below); the flush test's order assertion factored into
  `assert_the_pull_is_announced`.
- `core/crates/keepclone-core/tests/application_view.rs`:
  `a_note_a_refused_pass_reset_forgets_what_was_counted_against_it`.
- `core/doc/architecture/application-api.md`: in "The events", the
  `NoteChanged` entry includes refused passes and flushes, `NoticeRaised`
  and the order paragraph say "a completed pass", the flush paragraph
  drops the refused-pass clause, and a new paragraph says what a pass or
  flush refused after its pull announces, that the status is restated,
  and that a failed refresh is not retried; in the projection section,
  "a refusal moved nothing" is scoped to write commands.

## Tests

Done gate, shared target, sources touched first:

```yaml
cargo fmt --check:        clean
cargo clippy -D warnings: clean
cargo test:               955 passed, 0 failed, 39 ignored (on bace7f9)
generated-files status:   prints nothing
```

New or rewritten, each seen red (on the unchanged sources or under the
mutation the log records): refused pass announces its pull in order and
the note reads it; the reply is still `Refused`; a pull that applied
nothing announces nothing; the next pass and the next flush do not
announce it again; a refused pass enters no activity, raises no notice
(the next completed pass raises it) and leaves `last_attempt_failed` as
the completed pass before it left it; a purged note is
closed and announced once; a refused flush (Background, GoingAway)
announces its pull in order; a refused pass's reset spends the old
view. B086's `coming_back_to_the_foreground_announces_no_open_note` is
unchanged and passes.

## Documentation

`application-api.md` "The events" as above. `sync.md` and the slice
page ("open notes refreshed after a pass") needed no change.

## Follow-up

- A limit this task shares with the `Ok` path and did not introduce:
  `refresh_open_notes` takes the engine's reset records before its
  loop, so a refresh that fails part-way (a storage or document error on
  one open note) loses the resets of the notes after it. A reset note it
  did not reach stays open on the discarded document, and the next
  refresh does not know it was reset. The lead files it.
