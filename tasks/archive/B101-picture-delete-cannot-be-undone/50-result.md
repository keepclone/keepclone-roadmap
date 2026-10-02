# Result — B101

## Commit

Branch `fix/B101-picture-delete-cannot-be-undone`, one commit
(6016cf2 on f14ed83, not yet merged):

```text
fix(editor): take a picture's delete out of undo, and say so

A picture's removal was an ordinary undo step, but the same call
queues the picture's bytes for deletion. Undo put the entry back
while the delete still went out: this device drew the picture,
every other one answered BlobDeleted. As in Keep and ADR-0014 §5,
the removal is now one commit outside undo; earlier steps stay, and
no undo or redo brings the entry back. The viewer's confirm dialog
says "This cannot be undone."

Closes B101
```

## Summary

- Core: `Session::remove_attachment` ends the typing step (as any
  operation), commits pending writes as the person's, takes the entry
  off uncommitted through `editor::remove_attachment` (now answering
  `bool`), and commits with `commit_outside_undo` — the shape of
  `strip_labels` and `write_trash_stamp`. The blob path
  (`write_note_removing_blob`) is untouched: the delete is queued and
  sent as before.
- Shell: the viewer's confirm dialog keeps "Delete this image?" and
  its buttons, and gains the body "This cannot be undone." with
  `scrollable: true`. It stays the viewer's own function (T063).
- No message, binding or `Note` field change.

**For the reviewer — one deviation from the plan's analysis.** Loro
does not skip the spent attach step within the same press
(`undo.rs` transforms with `left_prior = true`, keeping the key; see
40-log.md). After a delete whose attach step is on this session's
stack, the first Undo is a dead press (answers changed, shows
nothing) and the second takes the edit below. The entry never comes
back by any undo or redo. This is the plan's accepted first Risk,
reaching the case with a step below too; the acceptance criterion
"still taken back by the next Undo" holds only when the attach is not
on the stack. The maintainer's call whether that is acceptable (as
B080's spent strip step is) or a follow-up.

## Changes

```yaml
core/crates/keepclone-document/src/session.rs:
  remove_attachment outside undo, documented (why, what stays, the
  spent attach step)
core/crates/keepclone-document/src/editor/text.rs:
  remove_attachment uncommitted, answers bool, documented
core/crates/keepclone-core/src/account/attachments.rs:
  remove_attachment's doc comment: no undo step, and why
core/crates/keepclone-document/tests/session.rs:
  four session tests (nothing to undo; typing before is the next
  undo; an absent hash writes nothing; a pending write stays a step)
core/crates/keepclone-core/tests/application_editor.rs:
  five behaviour tests under "a picture's delete is final"
core/doc/architecture/document.md:
  the rule list, the operation table row, and a paragraph in the trap
  "A write the session makes on its own has to be kept out of undo"
  (binds gain account/attachments.rs)
core/doc/architecture/application-api.md: the remove takes no undo step
core/doc/architecture/attachments.md: the remove_attachment row
mobile/lib/notes/pictures/attachment_viewer.dart: _confirmDeletion
mobile/test/notes/pictures/attachment_viewer_test.dart: the sentence
mobile/doc/architecture/pictures.md: "The viewer"
```

## Tests

- Red before the fix, green after (40-log.md has the output):
  - `undo_after_a_picture_delete_never_brings_it_back_and_reaches_the_typing`
  - `a_picture_attached_and_deleted_comes_back_with_no_undo_or_redo`
  - `a_picture_delete_leaves_the_redo_it_found`
  - `the_bytes_of_a_deleted_picture_are_deleted_after_an_undo`
    (the delete half green today; red on the entry coming back; its
    `BlobDeleted` read red by mutation: `free_unnamed` freeing nothing)
  - session: `a_picture_removal_leaves_nothing_to_undo`,
    `typing_before_a_picture_removal_is_still_the_next_undo`,
    `a_pending_write_before_a_picture_removal_stays_an_undo_step`
    (also red under the mutation dropping the first commit)
  - widget: `the question says the delete cannot be undone`
- Red by mutation only (it already held when the removal ran
  through `run`): `a_toggle_pressed_before_a_picture_removal_is_forgotten`,
  red with `caret_moved()` dropped from the new method.
- Guards green before and after:
  `a_picture_deleted_on_another_device_comes_back_with_no_undo_or_redo`,
  `removing_a_picture_the_note_does_not_hold_writes_nothing`,
  `a_picture_on_a_note_in_the_trash_is_not_removed` (unchanged).
- Gate on f14ed83 + B101: fmt, clippy clean; `cargo test` 1079
  passed (10 new), 39 ignored; `dart format` 0 changed; analyze clean; `flutter test`
  1400 (1 new); bindings/packages diff against f14ed83 empty.
- Not run here: no emulator; walked on 2026-09-24, see Device check.
  On a device, with the core rebuilt through `cargo ndk`: open a note,
  type, attach a picture, open it, Delete — the dialog shows "This
  cannot be undone."; confirm; press Undo in
  the editor — the tile does not come back (the first press may show
  nothing, see above); the next press takes the typing; Redo never
  brings the tile back.

## Documentation

Updated as listed. ADR-0014 §5 already says "with no undo" and is
unchanged.

## Follow-up

- The dead Undo press over a spent attach step (above) — the
  maintainer's call.
- B112 (already filed): an undone attach loses a pending blob's
  bytes. Unchanged here.

## Device check

```yaml
date:    2026-09-24
by:      the lead's agent
build:   a debug build of main at e6a87a6, APK sha256
         1db3685b2b597c9f6f9ea8ba6c74050a45f133bfbd6bae0cb724d5acd3171cc8
device:  emulator-5554
frames:  {keepclone}/screenshots/checks-e6a87a6
```

- **Attach, delete, Undo and Redo: PASS.** A picture from the real
  photo picker attaches; the viewer's Delete says "This cannot be
  undone."; after the delete, neither Undo nor Redo brings the tile
  back. The first Undo is the known dead press (`B113`).
  Frames: `B101-picture-attached.png`, `B101-viewer-dialog.png`,
  `B101-after-delete.png`, `B101-undo-1.png`, `B101-redo.png`.
