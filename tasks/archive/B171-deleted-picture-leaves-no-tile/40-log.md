# Log: B171

## Baseline (38c6db51, before the first edit)

```yaml
branch: fix/B171-deleted-picture-leaves-no-tile, cut at 38c6db51 (main)
cargo test --no-fail-fast:        1385 passed, 0 failed, 53 ignored
cargo test deleted_on_the_account: 1 (the existing
                                   a_picture_deleted_on_the_account_reads_delivered)
fvm flutter test:                 1608 passed
fvm flutter analyze:              No issues found
cairn arch check:                 10 notices (unused may_depend_on), no error
grep Failure_BlobDeleted blob_image.dart:        line 84 (a hit, as expected)
grep "blobDeleted.*broken_image" pictures.md:     line 140 (a hit, as expected)
```

## Red at the base (tests written first, lib untouched)

```yaml
core (tests/application_sync.rs), 5 of 6 new red:
  a_picture_deleted_on_the_account_leaves_the_card_and_the_note   red
  a_picture_deleted_on_the_account_stays_out_after_a_restart      red
  a_picture_deleted_on_the_account_whose_bytes_are_here_is_still_drawn
                                  red (the NoteChanged on a 410: F125's gap)
  a_transfer_that_learns_a_picture_deleted_on_the_account_says_so red
  a_drawing_that_learns_a_picture_deleted_on_the_account_says_so  red
  an_edit_after_a_picture_deleted_on_the_account_keeps_its_entry  green:
    a guard; the base never builds a write from the drawn list
mobile, 4 red:
  blob_image_test: a picture deleted on the account logs nothing
  blob_image_test: only bytes that are not the picture named draw broken
  attachment_tile_test: a picture deleted on the account keeps the box
    flat, with no glyph
  attachment_viewer_test: a page whose load answers it deleted says no
    sentence
mobile guards, green at the base (the plan says the shell already
handles a shorter list): the viewer stepping to the picture in its place
("Image 2 of 2") and closing on an empty list, the card re-emitted one
picture shorter at the height NoteCardMetrics predicts, and the
mismatch glyph / severe log
```

## Decisions

- **(B), the core leaves the picture out** — the plan's default,
  confirmed by the lead in the execution brief; open to the
  maintainer's veto at accept.
- **An upload answered 410 marks the open note changed** — from the
  lead's brief ("learning a deletion (a transfer download, an upload
  answered 410, a drawing's AttachmentBytes) ... marks the open note
  changed"). This closes F125's accepted gap; `pictures.md` and
  `attachments.md` said the opposite and are corrected.

## Deviations from the plan

- **`keepclone-sync/src/transfer.rs` changed** (not in Files to
  Modify). The engine's `TransferMoved` gains `deleted`, written as the
  `remember_deleted` row commits on a download's or an upload's
  deleted answer. The plan's before/after comparison alone cannot find
  the open notes to mark on a 410: the device holds the bytes, so the
  new set (deleted, no bytes) does not move. The comparison is still
  what rebuilds the views (`AttachmentStanding` before/after); the
  engine's list is what marks the open notes, as `uploaded`/`refused`
  already do. The facade's `TransferMoved` is unchanged.
- **`messages.rs` doc not edited** (Strategy 5 named it). Its doc
  comments are copied into the generated Dart
  (`mobile/packages/keepclone_core/.../messages.dart`), so an edit
  there makes the toolbox's "regenerating changes nothing" check fail,
  and the Boundaries forbid a regeneration. The rule lives on
  `attachments_of` and in `attachments.md` instead.
- **`core/doc/architecture/application-api.md` edited** (three short
  passages the change made false: the card's delivery paragraph, the
  `AttachmentBytes` line, "A transfer step that left every picture's
  answer as it was rebuilds no view"). Outside the brief's "keep doc
  edits to attachments.md and pictures.md"; kept to sentences so a
  rebase over F117 stays textual. `pictures.md` also lost the F125-gap
  sentence in "The mark".
- **The "a copy names what the record named" half of the plan's fifth
  test is not written.** A copy is sealed from bytes this device holds
  (ADR-0014 §4) and leaves off a picture it has no bytes for, so on the
  device that learnt the deletion a copy leaves the picture off whether
  or not this change exists; the test would pin §4, not this task. The
  write half is pinned
  (`an_edit_after_a_picture_deleted_on_the_account_keeps_its_entry`).
- Test support gains `a_database_file()` (`tests/support/two_devices.rs`)
  for the restart test.

## Tip

57fc7ca6 on the branch, one commit over 38c6db51. Core 1391 passed /
53 ignored, mobile 1615 passed; the counts and the commit are in
`50-result.md`.

## Rebase onto F117 (66398c69)

At the lead's request, `git rebase 66398c69` (F117 landed on main).
It applied without a conflict; the new tip is a75a9df4, one commit
over 66398c69.

The seam check covered F117's edits to the files and the rule this
task touches:

- `attachments.md`: F117 reworded only the re-seal section, which this
  task did not touch.
- ADR-0014's table now cites `mobile/doc/architecture/pictures.md` for
  the broken-glyph row ("the bytes are not the picture's"). That page
  still gives the glyph to `blobAddressMismatch` alone, so the two
  agree.
- `doc/toolbox.md` keeps the "regenerating changes nothing" check for
  the Flutter binding. The reason for leaving `messages.rs` alone still
  holds.
- `mobile/tool/golden_path_check.py` looks at no picture tile or glyph.
- The one Rust source F117 changed, the doc comment in
  `keepclone-crypto/src/lib.rs`, touches nothing here.
- `cairn context` still hands the new trap to `cards.rs` and
  `editor.rs`.

The full Definition of done ran again after the rebase; the figures
are in `50-result.md`.

## Review round 1 (on a75a9df4): accept after fixes

The fixes are amended into the one commit; the new tip is 77dfd0f6, on
66398c69.

1. **Test gap, from the lead's review.**
   `an_edit_after_a_picture_deleted_on_the_account_keeps_its_entry`
   opened the note after the transfer, so it could not fail if the
   core wrote to the open note on learning a deletion.
   - The guard now opens the note before the transfer.
   - `a_picture_deleted_on_the_account_leaves_the_card_and_the_note`
     now also asserts that the other device reads all three entries
     after this device's next pass (helper `named_on`).
   - The mutation was the one the reviewer named: `mark_open_notes_moved`
     calls `remove_attachment` on every open note for each
     `moved.deleted` address with no bytes held. Under it both tests
     failed (the other device read two entries, not three; 5 passed,
     2 failed). The mutation was then reverted, and the tree held no
     source diff.
2. **Trap in `attachments.md`.** It now names
   `OpenNoteEditor._readHoldsNothing` as the one shell reader that
   decides from the drawn list, and says why that is benign today. It
   also binds `mobile/lib/notes/editor/open_note_editor.dart`, so
   `cairn context` hands the trap to that file. That is a doc edit
   only; the shell is unchanged.
3. **`application-api.md`.** The card paragraph now says the picture
   is left out only once this device has learnt the removal (a
   download's 410 or a drawing's fetch), and drawn as any other until
   then. The reviewer listed an upload's 410 among the ways; the
   paragraph says that is learnt too, but the uploading device holds
   the bytes and keeps drawing the picture (ADR-0014's first row).
4. **`50-result.md`.** Findings 4 (`messages.rs` docs at the next
   regeneration) and 5 (the viewer pages by index) were added.

The full Definition of done ran again and is green. Figures are in
`50-result.md`.

Review round 2 (1e7b5bda): accept. The lead joined the split path in the
attachments.md trap and reworded finding 5 (the viewer case is a picture
before the one on screen going); tip 77dfd0f6.
