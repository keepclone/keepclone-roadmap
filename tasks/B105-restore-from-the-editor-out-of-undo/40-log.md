# Log — B105

## Baseline (6a34cb1, before any edit)

```text
cargo fmt --check                               exit 0
cargo clippy --all-targets -- -D warnings       exit 0
cargo test                                      see below
```

The baseline `cargo test` is not a clean count: the new behaviour tests
were written into `application_editor.rs` while it was still compiling,
so it built them, failed on them, and stopped at that binary. The
binaries before it passed (15, 2, 17, 14, 84, 34). The clean baseline
count is derived: 1055 passed after the change, minus the 9 tests this
task adds, is **1046 passed, 39 ignored**.

## Red before the fix (6a34cb1 plus the tests only)

`cargo test -p keepclone-core --test application_editor`:

```text
thread 'a_note_opened_from_the_trash_and_restored_has_nothing_to_undo'
  panicked at .../application_editor.rs:1552:5:
the restore is an undo step
thread 'a_trash_sent_with_the_note_open_leaves_nothing_to_undo_once_restored'
  panicked at .../application_editor.rs:1612:5:
the trash or the restore is an undo step
thread 'an_edit_before_a_trash_sent_here_is_the_next_undo_after_restore'
  panicked at .../application_editor.rs:1569:5:
assertion `left == right` failed
  left: "milk"
 right: ""
thread 'an_edit_before_a_trash_pulled_is_the_next_undo_after_restore'
  panicked at .../application_editor.rs:1569:5:
assertion `left == right` failed
  left: "milk"
 right: ""
test result: FAILED. 49 passed; 4 failed
```

The two "milk" failures are the Undo taking the Restore instead of the
typing. `pinning_an_open_note_is_an_undo_step` is a guard (acceptance:
pinned stays a step) and passed before as after.

The session's own tests (`keepclone-document/tests/session.rs`) call a
method that did not exist, so they were red-checked by mutation instead:
with `write_trash_stamp` committing through `commit()` rather than
`commit_outside_undo()`, three of the four fail
(`a_stamp_the_note_already_holds_writes_nothing`,
`trashing_and_restoring_leave_nothing_to_undo`,
`a_pin_made_before_a_trash_undoes_without_touching_the_stamp`).
`typing_before_a_trash_and_restore_is_still_the_next_undo` stays green
under that mutation: typing and the two stamp commits land inside
Loro's merge interval and fold into one step, which undoes to the same
state. The core test with the pulled trash is the one that pins it.

## Plan

Followed as written, D1-D4 as defaulted. One addition within the plan's
Risks: the pin-before-trash case got a session test
(`a_pin_made_before_a_trash_undoes_without_touching_the_stamp`); Loro
undoes the pin and leaves the stamp.

`application-api.md` also said a re-ranked note is an undo step "like
any register" (under MoveNote); now "every register but the trash
stamp".

## Done gate (after)

```text
cargo fmt --check                               exit 0
cargo clippy --all-targets -- -D warnings       exit 0
cargo test --no-fail-fast                       exit 0; passed 1055,
                                                failed 0, ignored 39
                                                (1046 + 9 new)
grep -n "write_trash_stamp" .../account/notes.rs
  217:            } => session.write_trash_stamp(value).map(|wrote| {
grep -n "takes that one and trashes" .../application-api.md
                                                nothing (exit 1)
git diff --stat 6a34cb1 -- core/bindings mobile empty
```

The four behaviour tests above are green after the fix.
