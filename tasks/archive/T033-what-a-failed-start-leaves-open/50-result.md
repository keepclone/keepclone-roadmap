# Result

## Under a lead

The lead's brief took over these steps of the `task-execute` skill:

- **Status changes**: the lead ran `roady task start T033` and runs `roady task review`; no `roady task` command and no store commit was made here.
- **Commit**: committed on the task branch `fix/T033-what-a-failed-start-leaves-open` in the repository, with the lead's permission; no push. No message is proposed.
- **Escalation**: goes to the lead.

## Commit

```text
fix(editor): close every open note even when one seal is refused
test(editor): show the seal at close before a pass can make it
```

Two commits on the task branch, now on aea760ac (main after T032; the lead rebased it): b10fca5c carries the change and the `Closes T033` footer, and 9135b01b, the review round 1 test fix, names T033 in its body. Tip: 9135b01b.

## Summary

A `Start` or a sign-out over an open account closes every editor session. Closing a note writes one thing: it brings the note's unsent edit due at once. When the store refused that write, the loop in `Account::close_open_notes` stopped there, so the notes after it in id order stayed open and the refusal named none of them. The loop now closes every session, keeps the first failure, and answers it. A refused `Start` or sign-out therefore leaves no editor session open, and the next one goes through. No core message changed.

V5 (the lead's addition): a refused single `CloseNote` had already closed the note (the session is dropped before the seal), yet `close_note_and_restate` returned before restating the status. It now restates either way, so a trashed note that was left out of the trash's instant for being open is named again.

Where to look: `close_open_notes` (account/notes.rs) and `close_note_and_restate` (application/editor.rs) are the two code changes; the rest is doc comments, the API page and three tests.

## Acceptance Criteria

| Criterion | Evidence | What it showed |
|---|---|---|
| A `Start` with one refused seal closes every open note; none answers as open; each sealed note owes its edit at once | `a_start_refused_by_one_seal_still_closes_every_note` (tests/session.rs): three notes typed into after the last pass, the first in id order refused | Passes. On the unchanged tree it fails: the two notes after the refused one still answer as open (output in `40-log.md`). Read off the file before any pass, the two later notes' `due_at` is earlier than the refused one's, which stays a cadence away. A close that drops the later sessions without sealing them fails it (mutation in `40-log.md`, review round 1); a pass alone could not show this, since every pass also brings an open note due. Then a pass, clock unmoved, sends the two sealed notes' edits and not the refused one's |
| The `Start` is still refused, and the next `Start` answers `Started` | same test | `Refused` first, `Started` after the store stops refusing |
| A sign-out refused the same way leaves no editor open; the next sign-out goes through | `a_sign_out_refused_by_one_seal_still_closes_every_note` | Passes: refused, phase still `Open`, no note open, the two later notes sealed (`due_at` read as in the `Start` test), next `SignOut` answers `Done`. Fails on the unchanged tree with two notes still open, and under the same mutation |
| V5: a refused `CloseNote` has closed the note and restates the status | `a_refused_close_has_closed_the_note_and_restates_the_status`: a trashed note held open, its seal refused | Passes: `Refused`, the note answers `NoteNotOpen`, and `StatusChanged` is raised. Fails on the unchanged tree: no event (`[]`) |
| The doc comments and the API page say what a refused `Start`, sign-out and `CloseNote` leave | diff of `start`, `close_every_editor`, `close_open_notes`, `close_note`, `close_note_and_restate`, the comment in `Session::start`, the doc on `Session::closed`, and `application-api.md` ("What `Start` drops", "What `Start` does to a session", "Leaving an open account cancels its passes") | The old sentences are gone: `grep -c -E "refuses nothing and reprojects|could not be sealed is not|untouched rather than|A close that was refused moved nothing|^writes nothing and leaves the pass in flight"` counts 1, 1 and 2 in `session.rs`, `editor.rs` and `application-api.md` at 69dc4fa2, and 0, 0, 0 on the branch. `start`'s old doc was false by omission (success path only), so it has no sentence to grep; its new paragraph is in the diff |
| `cargo fmt --check`, `cargo clippy --all-targets -- -D warnings`, `cargo test` clean | run from `core/` on the branch | See Tests |

## Changes

```yaml
core/crates/keepclone-core/src/account/notes.rs:
  close_open_notes: closes every session, answers the first failure
  close_note: doc only — an error means the seal failed and the note is
    closed all the same
core/crates/keepclone-core/src/application/editor.rs:
  close_note_and_restate: restates the status after a refused close too
  close_every_editor: doc only — what a refusal leaves
core/crates/keepclone-core/src/application.rs:
  start: doc only — refused only by a seal, and what a refusal leaves
core/crates/keepclone-core/src/application/session.rs:
  the comment in Session::start and the doc on closed: the account
  stays open with every editor closed; the next Start or sign-out
  goes through
core/crates/keepclone-core/tests/session.rs:
  three tests and four helpers (three_notes_being_written, still_open,
  due_at_of, sealed_after_the_refused_one);
  the doc of a_refused_sign_out_leaves_the_transfer_in_flight no longer
  says "writes nothing"
core/doc/architecture/application-api.md:
  the three passages, and a paragraph each on a refused Start and a
  refused CloseNote
```

Not changed, as the Boundaries say: `Account::close_note`'s code, `SyncEngine::close` and `bring_due_forward`, every type in `messages.rs` (no bindings regeneration), `start_and_announce`, the `Command::Start` row of the phase yaml, the revocation path, anything under `mobile/`.

## Tests

```yaml
cd core && cargo fmt --check:                          clean
cd core && cargo clippy --all-targets -- -D warnings:  clean
cd core && cargo test:                                 clean — 98 test binaries, 1715 passed, 0 failed, 57 ignored (live tests)
cairn arch check (repo root):                          no findings
```

All four ran on the tip 9135b01b. No check was run by hand or on a device; the plan names none.

## Documentation

Updated: the doc comments and API page passages above. Left alone: the `Command::Start` row of "`Start` settles the phase" (T031's S19), and the doc on `Session::the_server_signed_this_device_out` (T035's path), which says nothing false about a refused close.

## Follow-up

None filed.

# Noticed
- The new due_at check compares Option<i64> values, and None sorts below Some, so a NULL due_at would pass too; nothing produces one there today (reviewer, nit).

Tip after the lead's rebase onto b3bf7035: `ce56ee9c` (two commits, the same change as 9135b01b).
