# Result

## Commit

```text
test(sync): show text typed in an open note survives a fork as a copy

No facade test held a note open with typed text not yet due when a
fork from past the horizon arrived. Each part was tested on its own, at
separate layers; this test drives the whole case in one pass, through
the API a shell uses.

Closes T034
```

Committed as `26e11664` on `test/T034-test-conflict-detection-in-open-note` (the
lead's brief gave permission). Not pushed.

## Steps the lead's brief took over

- Status changes: the lead ran `roady task start T034`; this execution
  ran no `roady task` command and committed nothing in the store.
- `roady task review`: left to the lead, who commits the log and this
  result.
- Commit: made by the executor on the task branch, with permission from
  the brief, instead of only proposing a message.
- V1 (deprecate): overruled by the lead; the task is the one test.

## Summary

One new test at the facade,
`text_typed_in_an_open_note_when_a_fork_arrives_is_kept_as_a_copy`, in
`core/crates/keepclone-core/tests/application_view.rs`, beside the
file's other fork tests and built from its fixtures. The shell has the
note open and drawn, the other device runs past the horizon, the shell
types "eggs " without the clock moving (the text is not due), and one
`SyncPass` runs. It passed on the unchanged tree; no source changed.

## Acceptance Criteria

1. **One test drives the whole case at the shell's API.** Evidence: the
   new test, from the events and reads of that one pass:
   - one `NoteChanged { origin: Remote }` for the note;
   - one `NoticeRaised` naming the note, a different copy id, cause
     `Horizon`;
   - the view drawn after typing, before the pass, answers
     `ViewOutOfDate`; a fresh read answers a later view, and nothing of
     the refused keystroke is in the note;
   - the note reads as `pulled()` (nothing typed here);
   - the copy, opened on this device, reads "eggs oat Oat milk";
   - after the other device's pass it holds the note as `pulled()` and
     the copy as "eggs oat Oat milk". The shell ran no second pass, so
     the copy went out in the fork's pass.

   Shown able to fail, both by a scratch edit reverted before commit:
   - copy decision broken (`owes_an_edit` in `keepclone-sync/src/fork.rs`
     made to ignore `due_at`): the test fails at the notice count,
     `left: 0, right: 1`, the events showing only the `NoteChanged`.
   - the copy's expected text changed to "oat Oat milk": fails with
     `assertion failed: the copy holds what was typed`,
     `left: "eggs oat Oat milk"`.
2. **No source file under `core/crates/*/src` changes.** Evidence:
   `git diff --stat ce56ee9c` lists only `tests/application_view.rs`.
3. **fmt, clippy and test are clean.** Evidence: see Tests.

## Changes

- `core/crates/keepclone-core/tests/application_view.rs`: the test, and
  two helpers local to it: `the_one_notice` (the single notice a pass
  raised, checked against the note) and `body_of_closed` (open, read and
  close a note the shell does not hold).

## Tests

From `core/` on the branch:

- `cargo fmt --check`: clean.
- `cargo clippy --all-targets -- -D warnings`: clean.
- `cargo test`: exit 0; 1716 passed, 0 failed, 57 ignored (the live
  sync tests, run by hand only).
- `cairn arch check` (repository root): no findings.

## Documentation

None changed. The behaviour the test pins is already described in
`core/doc/architecture/application-api.md` (the reset paragraphs) and
`doc/architecture/sync-loop.md` ("Forks"); the test did not show them
wrong.

## Follow-up

None.

# Noticed
- body_of_closed nearly repeats read_closed in application_copies.rs; both local to their files by the plan's boundary (reviewer, nit).
- The "copy was pushed" claim fails first at an unwrap on the other device's read with no message; the assertion carrying the message is never reached (reviewer, nit).
