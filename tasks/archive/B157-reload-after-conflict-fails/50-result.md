# B157 result

## Commit

Committed as `d33105ec` on `fix/B157-reload-after-conflict-fails`, on
main's `688e613c`.

```text
fix(sync): close an open note whose reload after a conflict fails

When a fork reset an open note and the reload from the reset row
failed, the account kept the session over the document the reset
replaced and waited for a later refresh. Every edit, pin or label
change in that window was refused, the screen was not told, and what
was typed was dropped when a later reload landed.

The reset is now applied in the step that took it: the session is
dropped first, then the note is read and reopened. On a failure the
note is reported changed and stays closed, as a deleted note does, so
the editor's NoteNotOpen path opens it again on the reset row. The
carried-over set of waiting resets goes.

Closes B157
```

## Summary

`Account::refresh_open_notes` dispatches each note a fork reset to
`reopen_reset_note`, which removes the session, marks the note changed,
then reads and reopens it (marking it reset on success). A read or
reopen that fails leaves no session and is still answered, so the pass
ends `Refused`. `unapplied_resets`, its line in `close_note` and the
guard in `nothing_reached` are gone. The success path, the tombstone
arm, the merge arm, the engine's open mark (D4), messages, bindings and
`mobile/` are unchanged. D1-D5 taken as written.

Step 1 at the base (`40-log.md`): the edit after the heal answered
`Record(BehindCheckpoint)`, the laptop showed "list bread" until the
next pass dropped it, and the phone pulled "list milk eggs" — as
traced; no pending import and no merge of the pre-reset text.

## Acceptance Criteria

Each new test was run at the base (`9b6f86b7` source, these tests):
6 of 7 fail there, and the seventh fails there once its fault is the
reset's (`40-log.md`). Test files are under
`core/crates/keepclone-core/tests/`.

```yaml
edit after a failed reopen and a heal is NoteNotOpen; stored and pulled note is the reset note alone:
  account_sync.rs an_edit_after_a_reset_that_would_not_reopen_is_refused_as_not_open
  base: Err(Record("... builds on history from before this checkpoint"))
  also: a_pin_after_a_reset_that_would_not_reopen_lands_on_the_reset_note
    (SetPinned from outside the editor reaches the phone on "list milk
    eggs"; base: the pin is refused the same way)
NoteChanged{Remote} in the failed step; OpenNote after heal Done; read shows reset note; drawn view (0) ViewOutOfDate:
  application_view.rs a_reset_that_would_not_reopen_closes_the_note_until_it_is_opened_again
    (NoteChanged counted exactly once; Note and Edit before the reopen
    answer NoteNotOpen; body == the pulled text; view 0 refused and the
    read's view > 0)
  base: NoteChanged count 0, expected 1
  account level: a_reset_note_that_would_not_reopen_is_closed_and_reported_changed
OpenNote while the row still will not read is refused and holds no session:
  application_view.rs a_reset_note_that_still_does_not_read_is_refused_when_opened_again
    (OpenNote Refused, then Note answers NoteNotOpen)
  account_sync.rs a_reset_note_that_still_does_not_read_is_not_opened_again
    (open_note Err, holds_note_open false, note() Err — not "list")
  base: both fail (OpenNote answers Done on the still-held session)
a pass whose reopen failed ends with that failure:
  facade: PassFinished{Refused} in the first test above; account:
  sync_pass Err(Record(_)) in ..._is_closed_and_reported_changed;
  a_pass_whose_refresh_fails_answers_that_failure unchanged and passing
no reset carried to a later pass:
  account_sync.rs a_reset_that_would_not_reopen_is_not_applied_by_a_later_pass
    (reopened, typed "shopping ", next pass: no reset reported and the
    text kept); base: the keystroke is refused BehindCheckpoint
the other reset note still reopens:
  a_refresh_failing_on_one_reset_note_still_reopens_the_others, unchanged, passes
docs say a reset that will not reopen ends the session, none says a reset waits:
  refresh_open_notes / reopen_reset_note doc comments, sync.md,
  application-api.md (diff); grep for "keeps its reset", "reset waits",
  "unapplied", "B157" over core/ doc/ mobile/ finds only the engine's
  unrelated `Unapplied` type (at the base it found sync.md:507, :730,
  application-api.md:1423, :2056 and the two source files)
core gate clean: see Tests
```

## Changes

```yaml
core/crates/keepclone-core/src/account/notes.rs:
  refresh_open_notes: takes the resets and sends each reset note to
    reopen_reset_note; no carry-over
  reopen_reset_note (new): drops the session, marks changed, reads and
    reopens; marks reset on success
  refresh_open_note: the reset arm goes
  nothing_reached: the reset guard and its doc paragraph go
  close_note, take_changed_open_notes: docs
core/crates/keepclone-core/src/account.rs:
  unapplied_resets and its initialiser go; record_stepped's and
  bring_open_notes_up's docs say a reset that will not reopen ends
  the session
core/crates/keepclone-core/tests/account_sync.rs:
  five tests (see the criteria); the two carry-over tests rewritten
  to the new claim
core/crates/keepclone-core/tests/application_view.rs:
  two facade tests over a database file with the reset fault;
  a_window_at_zero_over factored out of the at-zero arrangement;
  declares support/unreadable_note.rs (dead_code allowed: two of its
  four faults are used here)
core/doc/architecture/sync.md: the open note's bullet under "A local
  edit's import never waits" and the fork SD's last line
core/doc/architecture/application-api.md: the refresh row of the tick
  table, the refresh paragraph under the events, and the deletion
  sequence paragraph
```

## Tests

From `core/`, as `doc/toolbox.md` gives them:

```yaml
cargo fmt --check:                               clean
cargo clippy --all-targets -- -D warnings:       clean
cargo test --no-fail-fast:                       1471 passed, 0 failed, 54 ignored
```

The same three checks gave the same results on the rebased tip
`d33105ec`, and `cairn arch check` and `cairn adr check` reported no
findings. The timing test passed on the first run. No bindings regeneration and
no mobile run: no message, binding or shell change (D5). Nothing run
by hand or on a device.

## Documentation

`sync.md` and `application-api.md` as above. A grep over `core/`,
`doc/` and `mobile/` for "keeps its reset", "reset waits",
"unapplied" and "B157" finds only the engine's unrelated `Unapplied`
type. No ADR touched. `mobile/doc/architecture/editor.md` already
describes the `NoteNotOpen` -> `OpenNote` recovery this relies on.

## Under the lead's brief

The lead took over `roady task start`, `roady task review` and the
commit; this result and the log are left uncommitted in the store.

## Follow-up

- `B161` (backlog) is the view log a refresh leaves when it ends a
  session; this task adds one more such path, as its plan says, and
  does not fix it.
