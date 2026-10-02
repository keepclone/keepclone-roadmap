# Result — B112

## Commit

```text
fix(editor): keep an undone attach from losing a picture's only bytes

Attaching a picture was an undo step, and the undo took the entry off
with no delete owed. The next transfer pass then forgot a pending
blob, the only copy of its bytes, and a redo named an address with no
bytes anywhere; an uploaded one was left on the account as an orphan.

The attach is now committed outside undo, in the removal's shape: it
ends the typing step, commits pending writes as the person's step and
leaves both stacks as they were. A wrong picture is deleted from the
viewer, which owes the delete (ADR-0014 §5). The dead Undo press over
an attach step a removal spent goes with it.

Closes B112
```

Committed on `fix/B112-undone-attach-keeps-its-bytes`: tip 6103f86,
base 468176d.

## Summary

`Session::add_attachment` takes `Session::remove_attachment`'s shape:
`caret_moved()`, `document.commit()`, `editor::add_attachment`
(uncommitted, answering whether it wrote), `commit_outside_undo()` only
if it wrote. No path drops a picture's entry without the delete
ADR-0014 §5 asks for; undo and redo never add or take off a picture.
The blob path (`attach_picture` → `write_note_with_blob`) is unchanged.
No message, binding, shell or sync-crate change.

Where to look: `session.rs` `add_attachment` (the whole fix), the
`document.md` trap paragraph (V3's rewrite), and the FLIP of B101's
dead-press test.

## Changes

```yaml
core/crates/keepclone-document/src/editor/text.rs:
  add_attachment writes uncommitted and answers bool, as
  remove_attachment, strip_labels and write_trash_stamp do
core/crates/keepclone-document/src/session.rs:
  add_attachment as above, documented (why no step, what stays);
  remove_attachment's doc comment loses the sentence on the attach step
  it spent (code untouched)
core/crates/keepclone-core/src/account/attachments.rs:
  attach_picture's doc comment: the attach is no undo step, and why
core/crates/keepclone-document/tests/session.rs:
  "a picture's attach": T4-T8 and a toggle test; the module comment
  names the four writes outside undo
core/crates/keepclone-core/tests/application_editor.rs:
  "a picture's attach is no undo step": T1-T3, T9; B101's dead-press
  test flipped and renamed the_first_undo_after_a_picture_delete_
  takes_the_typing; one B101 test's doc comment corrected
core/doc/architecture/document.md:
  rule list (two operations outside undo), add_attachment row, the
  trap's picture paragraph (attach and removal; one sentence on Loro
  keeping a map key over an excluded commit, which B113 rests on)
core/doc/architecture/application-api.md:
  "attach is an Operation and remove is too": neither takes a step
core/doc/architecture/attachments.md:
  attach_picture row: no undo step; a wrong picture via remove
mobile/doc/architecture/pictures.md:
  "Bringing a picture in": one paragraph, doc only (V4)
```

## Tests

```yaml
new, each seen red on d04fe2b or under its mutation (40-log.md):
  application_editor:
    undo_after_an_attach_takes_the_typing_and_leaves_the_picture   T1
    a_picture_attached_and_undone_is_still_uploaded                T2
    every_picture_a_note_names_after_undo_and_redo_is_on_the_account T3
    an_uploaded_picture_outlives_an_undo                           T9
    the_first_undo_after_a_picture_delete_takes_the_typing       FLIP
  session:
    a_picture_attach_leaves_nothing_to_undo                        T4
    typing_before_a_picture_attach_is_still_the_next_undo          T5
    a_toggle_pressed_before_a_picture_attach_is_forgotten   (for T5's
                                                            mutation)
    a_pending_write_before_a_picture_attach_stays_an_undo_step     T6
    attaching_the_picture_the_note_holds_writes_nothing            T7
    a_picture_attach_leaves_the_redo_it_found                      T8
unchanged and green: the other four B101 application tests and its
  session tests; operations, application_copies and the rest
gate (40-log.md quotes each line):
  cargo fmt --check: clean
  cargo clippy --all-targets -- -D warnings: clean
  cargo test on 468176d + this change: passed 1151, failed 0,
    ignored 42 (10 of them new here; the FLIP is a rewrite, not an
    addition)
  greps and the diff stat over bindings, mobile/lib, mobile/packages,
    keepclone-sync: as the plan expects
```

Phone step: none needed. Nothing in the shell changed and no
composition is involved; the core's reply already drives the Undo
button (`_answered` → `_canUndo`). On the emulator the change reads as
(Device check):
type, attach a picture, Undo: the typing goes, the picture stays; on a
fresh note the Undo button stays dark after an attach.

## Documentation

Updated: the four core docs and one sentence in mobile's pictures.md,
as listed. ADR-0014 holds as written and is untouched. Grepped
`core/doc`, `mobile/doc`, `doc/` and the core crates for any other
sentence making the attach an undo step or naming the spent attach
step: none left.

## Deviations from the plan

- T5's mutation ("drop caret_moved()") cannot turn T5 red: Loro splits
  the typing either side of an excluded commit into two steps anyway
  (the measurement `document.md` already records). A toggle test pins
  `caret_moved()` instead; T5 stays, in a stronger shape (typing on
  both sides of the attach).
- T2 asserts the server holds the address, not the plaintext: the fake
  server stores sealed bytes.
- The gate grep for "The attach takes an undo step" could not fail on
  the baseline (the sentence broke across two lines); the edit was
  judged by reading it.
- Two doc comments the change made false were corrected outside the
  plan's file list's wording: `Session::remove_attachment`'s (doc only)
  and one B101 test's (body unchanged).

## Findings to file

- B113's spent label step is untouched (as bounded): an undo of a step
  holding only purged label ids still answers changed and shows
  nothing.

## Follow-up

None beyond B113.

## Device check

```yaml
date:    2026-09-25
by:      the lead's agent
build:   a debug build of main at 26eabe0, APK sha256
         461aac5d51116b3d16fdd98ba1a854e723551fb84fd4b0cfcb24a382c685bcdd
device:  emulator-5554
frames:  {keepclone}/screenshots/26eabe0
```

- **Type, attach a picture, Undo: PASS.** The typing goes and the
  picture stays; Undo is then dark and Redo lit. On a fresh note, no
  Undo shows after an attach. Frames: `B112-typed-then-attached.png`,
  `B112-undo-takes-typing-keeps-picture.png`,
  `B120-picture-only-attached.png`.
