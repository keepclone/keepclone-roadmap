# Log — B101

## Baseline (092874a, before any edit)

```text
cd core && cargo fmt --check                          FMT_OK
cd core && cargo clippy --all-targets -- -D warnings  CLIPPY_OK
cd core && cargo test                                 passed 1060 failed 0 ignored 39
cd mobile && fvm flutter analyze                      No issues found!
cd mobile && fvm flutter test                         +1395: All tests passed!
```

## The plan's reading of Loro's transform was wrong

The plan read loro-internal 1.16 as dropping a map key when an undo
is transformed over an excluded commit that touched it, so the spent
attach step would be skipped within the same press. It is not:
`undo.rs` (`fn undo`, step 3) calls
`event_a_prime.transform(event_b_i, true)`, and `MapDelta::transform`
drops a key only when `!left_prior`. The attach's undo therefore keeps
its delete of the (already deleted) key, `_apply_diff` writes it, the
peer's counter moves, and `perform` counts the press as executed and
pushes a redo item — it never reaches the "this undo is a no-op" loop.

Measured through the API (typing "milk", attach, delete, then
undo ×3, redo ×3, undo ×2, redo ×2):

```text
[("milk",0), ("",0), ("",0), ("milk",0), ("milk",0), ("milk",0),
 ("",0), ("",0), ("milk",0), ("milk",0)]
```

- the entry never comes back, in either direction: the redo of the
  spent step recomputes to an empty diff and Loro skips it
- the first undo after the delete is a dead press: it answers
  `changed: true`, shows nothing, and the next press takes the typing

That is the plan's first Risk (the spent step lights Undo, accepted as
B080's spent strip step is) reaching further than the plan said: it
also costs a press when a step sits below the attach. The plan's
second Risk (the redo re-adds the entry, stop and report) did not
happen. The first core test now asserts the measured sequence, and
`document.md` states it. **Open for the maintainer:** AC "an edit made
before the delete is still taken back by the next Undo" holds when the
removed picture's attach step is not on this session's stack (the
session test), and takes a second press when it is. Not fixed here:
skipping it would mean an undo that re-presses on a change-less step,
a change to `Session::undo` for every spent step (B080's too), outside
the plan's boundaries.

## A guard written against the wrong pass

`the_bytes_of_a_deleted_picture_are_deleted_after_an_undo` first sent
`TransferPass` and was red for the wrong reason: blob deletes go out
in the sync pass (`pass.rs`, `send_blob_deletes`), not the transfer
pass. It sends `SyncPass` now; the delete half is green on today's
code, as the plan expected, and the test is red today only on the
entry coming back.

## Red before the fix (today's session and editor, new tests in place)

```text
application_editor (keepclone-core):
a_picture_delete_leaves_the_redo_it_found ... FAILED   (registers(&removed).1)
undo_after_a_picture_delete_never_brings_it_back_and_reaches_the_typing ... FAILED
  left: [("milk", 1), ("milk", 0)]   right: [("milk", 0), ("", 0)]
the_bytes_of_a_deleted_picture_are_deleted_after_an_undo ... FAILED
  assertion failed: read(&mut shell, &note_id).attachments.is_empty()
a_picture_attached_and_deleted_comes_back_with_no_undo_or_redo ... FAILED
  left: [("", 1), ("", 0), ("", 1), ("", 0)]   right: [("", 0); 4]
a_picture_deleted_on_another_device_comes_back_with_no_undo_or_redo ... ok  (guard)
a_picture_on_a_note_in_the_trash_is_not_removed ... ok  (B087, unchanged)

session (keepclone-document):
a_picture_removal_leaves_nothing_to_undo ... FAILED
typing_before_a_picture_removal_is_still_the_next_undo ... FAILED
  left: (["tea"], 1)   right: ([""], 0)
a_pending_write_before_a_picture_removal_stays_an_undo_step ... FAILED
removing_a_picture_the_note_does_not_hold_writes_nothing ... ok  (already true)
```

Mutation for the pending write (the fix without its first
`document.commit()`): only
`a_pending_write_before_a_picture_removal_stays_an_undo_step` fails
(session.rs:538, "the pending pin went out of undo").

Widget test, before D3:

```text
the question says the delete cannot be undone [E]
  Actual: Found 0 widgets with text "This cannot be undone."
```

## Gate (final tree)

```text
cd core && cargo fmt --check                          FMT_OK
cd core && cargo clippy --all-targets -- -D warnings  CLIPPY_OK
cd core && cargo test                                 passed 1069 failed 0 ignored 39  (1060 + 9)
cd mobile && fvm dart format .                        Formatted 206 files (0 changed)
cd mobile && fvm flutter analyze                      No issues found!
cd mobile && fvm flutter test                         +1396: All tests passed!  (1395 + 1)
grep commit_outside_undo session.rs                   509, inside remove_attachment
grep "This cannot be undone" attachment_viewer.dart   157, one line
grep -A2 "remove is too" application-api.md           "the remove takes none"
git diff --stat 092874a -- core/bindings mobile/packages   empty
```

## Review round 1

The review approved, with two test gaps. Both are folded into the one
commit, rebased onto f14ed83 (B108, B100, D020); no conflicts.

- `caret_moved()` in `Session::remove_attachment` was pinned by
  nothing. New session test
  `a_toggle_pressed_before_a_picture_removal_is_forgotten` ("ab", bold
  toggled at 2..2, removal, "c" typed, not bold). Red with
  `caret_moved()` dropped (panicked at session.rs:523), green restored.
- `the_bytes_of_a_deleted_picture_are_deleted_after_an_undo` checked
  only the server's delete. It now also runs a TransferPass after the
  SyncPass and asserts that `AttachmentBytes` answers
  `Refused { BlobDeleted }`, which pins this device freeing its own
  copy. Red when `free_unnamed` frees nothing (a temporary mutation in
  blobs.rs, reverted): `left: Bytes { .. }`,
  `right: Refused { BlobDeleted }`.
- The dead press stays out; the lead files the follow-up.

Gate on the rebased tip:

```text
cd core && cargo fmt --check                          FMT_OK
cd core && cargo clippy --all-targets -- -D warnings  CLIPPY_OK
cd core && cargo test                                 passed 1079 failed 0 ignored 39  (B101: 10 new)
cd mobile && fvm dart format .                        Formatted 207 files (0 changed)
cd mobile && fvm flutter analyze                      No issues found!
cd mobile && fvm flutter test                         +1400: All tests passed!  (B101: 1 new)
git diff --stat f14ed83 -- core/bindings mobile/packages   empty
```
