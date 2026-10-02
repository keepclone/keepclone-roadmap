# Result: B171

## Commit

On `fix/B171-deleted-picture-leaves-no-tile`, base 66398c69 (main with
F117), tip 77dfd0f6 (one commit, review round 1 amended in):

```text
fix(notes): leave a picture the account deleted out of the note

A picture whose bytes the account answered deleted drew a broken-image
glyph, "This image cannot be displayed", on the card and in the
editor: a device that never held the bytes showed a broken picture
nobody broke there. ADR-0014 draws no tile for it, and the old client
packed the collage without it.

The core now leaves an address that is deleted on the account and has
no bytes on this device out of Card.attachments and the editor's
Note.attachments, from the persisted row, so it stays out after a
restart. Learning a deletion (a transfer's download or 410, a
drawing's AttachmentBytes) rebuilds the views and reports the open
note; a 410 used to mark no open note. The note's own list is left
whole, and the shell's glyph is kept for a mismatch only.

Closes B171
```

## Summary

ADR-0014's "What a device draws" row — the account says deleted:
nothing, the tile is not drawn — now holds. The core decides it (the
plan's (B), confirmed by the lead, vetoable at accept): no message
shape changed, no bindings regenerated, no ADR revised. The shell
draws what it is handed; its broken glyph is left to
`BlobAddressMismatch`.

Where to look first: `application/cards.rs` (`attachments_of` filters),
`application/transfer.rs` (what a step compares), `application/calls.rs`
(a drawing's deleted answer now raises events), and the trap in
`core/doc/architecture/attachments.md`.

## Changes

```yaml
core/crates/keepclone-sync/src/blobs.rs:
  deleted_not_held: deleted_on_account rows with no blob_contents row
core/crates/keepclone-sync/src/engine.rs:
  deleted_blobs_not_held, one transaction
core/crates/keepclone-sync/src/transfer.rs:
  TransferMoved.deleted, written on a download's and an upload's
  deleted answer as the row commits
core/crates/keepclone-core/src/account/attachments.rs:
  AttachmentStanding {undelivered, deleted}; attachment_standing();
  a pass step marks the open notes naming moved.deleted; a drawing's
  download answered deleted marks them too
core/crates/keepclone-core/src/account.rs, lib.rs: re-export it
core/crates/keepclone-core/src/application/cards.rs:
  attachments_of takes the standing and drops the deleted-not-held
core/crates/keepclone-core/src/application.rs, application/editor.rs:
  the projection and read_note read the standing once per answer
core/crates/keepclone-core/src/application/transfer.rs:
  a step reprojects when the standing moved (was: undelivered only)
core/crates/keepclone-core/src/application/calls.rs:
  a parked AttachmentBytes answered BlobDeleted reprojects and reports
  the changed open notes from arrived()
mobile/lib/notes/pictures/blob_image.dart:
  drawsBroken is BlobAddressMismatch alone; a BlobDeleted load draws
  the placeholder and reportBroken logs nothing
mobile/lib/notes/pictures/attachment_tile.dart, attachment_viewer.dart:
  _Broken comments say what the glyph is for now
```

## Tests

```yaml
# the tip figures are for 77dfd0f6, on 66398c69; the base
# figures were taken at 38c6db51. F117 changed one Rust source there, a
# doc comment in keepclone-crypto, so no test compiles differently
core, cargo test --no-fail-fast:   base 1385 passed / 53 ignored
                                   tip  1391 passed / 53 ignored, 0 failed
cargo test -p keepclone-core deleted_on_the_account: 7 pass (>= 5)
  new, red at the base: leaves_the_card_and_the_note,
    stays_out_after_a_restart (no blob request after reopening),
    whose_bytes_are_here_is_still_drawn (lists it; the 410 reports the
    open note), a_transfer_that_learns_..._says_so,
    a_drawing_that_learns_..._says_so
  new, a guard green at the base: an_edit_after_..._keeps_its_entry
    (the note is opened before the transfer; the other device reads
    all three entries after this one wrote)
  leaves_the_card_and_the_note also asserts the other device reads all
    three entries after this device's next pass
  mutation check (review round 1): mark_open_notes_moved calling
    remove_attachment on every open note for each moved.deleted address
    with no bytes held. Both tests above fail under it (the other
    device reads two entries, not three; 5 passed / 2 failed); reverted
cargo fmt --check, cargo clippy --all-targets -D warnings: clean
mobile, fvm flutter test:          base 1608, tip 1615, all passed
  red at the base: BlobDeleted logs nothing; drawsBroken false for it;
    a tile answered BlobDeleted keeps the flat box with no glyph; a
    viewer page answered BlobDeleted says no sentence
  guards green at the base: the mismatch still logs severe and draws
    the sentence; the viewer steps to the picture in its place
    ("Image 2 of 2") and closes on an empty list; a card re-emitted one
    picture shorter draws 2 tiles at NoteCardMetrics' height
fvm dart format .: 0 changed; fvm flutter analyze: no issues
grep Failure_BlobDeleted blob_image.dart: nothing
grep "blobDeleted.*broken_image" pictures.md: nothing
cairn arch check: the same 10 notices as the base, no error
seam with F117: the rebase applied without a conflict; ADR-0014's
  glyph row now cites pictures.md, which gives the glyph to
  blobAddressMismatch alone, so the two agree (40-log.md)
```

Not run here: the device step below (it ran on the dcb097b batch,
*Device check* below), `live_sync`/`live_attachments` (not in the
gate).

### Device step, for the next APK batch (A and C, the host stack)

1. Sign A and C into one account on the host stack.
2. On A, make a note with 3 pictures; let it sync and the pictures go
   up; on C, wait until the card and the editor show all 3 pictures.
3. On A, open the note, open one picture in the viewer, Delete it.
4. On C, after the next sync: the card and the editor show 2 tiles,
   no broken glyph, no grey box left over; the viewer counts "of 2".
5. Restart C: still 2 tiles from the first frame, no flicker to 3.
6. On A: the picture goes on the delete, as before.

The window this task closes — C learning the deletion before the edit
that made it — is one flush wide and is proven by the core tests, not
by this step; the step is a regression check of the ordinary path.

## Documentation

- `core/doc/architecture/attachments.md`: a section "A picture the
  account deleted is drawn nowhere" and its trap "The list a card
  draws is not the note's list" (binds `cards.rs`, `editor.rs` and
  `open_note_editor.dart`, whose `_readHoldsNothing` is the one shell
  reader that decides from the drawn list — weighed, benign today); the
  facade surface names `attachment_standing` and the pass's deleted
  marks; the 410 sentence no longer says it marks no note.
- `core/doc/architecture/application-api.md`: three sentences the
  change made false (the card's delivery paragraph, `AttachmentBytes`,
  the transfer step's rebuild). The card paragraph says the picture is
  left out once this device has learnt the removal, and how it learns
  it.
- `mobile/doc/architecture/pictures.md`: the table splits `blobDeleted`
  from `blobAddressMismatch`, a paragraph says why, and "The mark"
  loses F125's 410 gap.
- Deliberately left alone: `messages.rs` docs (copied into the
  generated Dart; editing them would need a regeneration the
  Boundaries forbid), ADR-0014 (its table is the rule), `frontend/`.

## Findings to file

1. **`attachments_not_on_device` counts a picture the account deleted**
   (the plan's note, unchanged by this task on purpose — the status's
   picture sections are a Boundary). A device that learnt a deletion
   and holds no bytes still counts that picture as "not on this device"
   on the sync screen until the edit that removed it arrives and the
   free forgets the row — a count of something that is never coming.
2. **A free of an unnamed deleted marker rebuilds the views once.**
   When the edit that removed the picture arrives, the next transfer's
   free forgets the `deleted_on_account` row, the standing moves, and
   that step reprojects although no card changes (the pull already
   rebuilt them). One walk per such free; harmless, noted in case the
   `live_sync` or attachments measurements show it.
3. **A rebuild per deletion learnt on a first sync** (the plan's Risk):
   each download step answered deleted reprojects. Not measured here.
4. **`messages.rs`'s `Card.attachments` and `Note.attachments` docs**
   ("Empty rather than absent on a note holding no picture") should say
   they are the drawn list, not the note's own, at the next
   regeneration. They were left alone here because the comments are
   copied into the generated Dart, so a doc edit forces a regeneration
   the Boundaries forbid.
5. **The viewer pages by index** (`attachment_viewer.dart:56-72`): when
   the list comes back without a picture BEFORE the one on screen, the
   index stays and the viewer silently shows the next picture ("2 of 2"
   when the first of three goes while the second is on screen), with
   nothing to say the page changed under the person. A picture on
   screen that goes is the intended, tested step to the next. The
   plan left the shortening logic unchanged; the widget test pins the
   step as it is.

## Follow-up

None beyond the findings; the maintainer's veto on (B) stands open at
accept.

## Device check

```yaml
date:    2026-09-27
by:      the lead's agent
build:   a debug build of main at dcb097b, APK sha256
         49ddb8285e58a70e77deacd39daff07c54d334b9d2cbab5806b97138aeb924b1
devices: A, the Galaxy S23 (SwiftKey); C, emulator-5554;
         on one account on the machine-wide stack
frames:  {keepclone}/screenshots/dcb097b
```

The emulator alone could not run it: a second instance of the AVD
refuses to start beside one that is not read-only.

- **Steps 1-2: PASS.** A made "Threepics" with 3 pictures; C showed all
  3 on the card and in the editor.
  Frame: `phone-B171-11-C-three-tiles.png`.
- **Step 3: done.** A deleted image 2 from its viewer.
- **Step 4: PASS.** C shows 2 tiles, no broken glyph, no grey box; its
  viewer reads "Image 1 of 2".
  Frames: `phone-B171-11-C-two-tiles.png`,
  `phone-B171-11-C-viewer-of-2.png`.
- **Step 5: PASS.** After a force-stop of C, 2 tiles from the first
  frame. Frame: `phone-B171-11-C-after-restart.png`.
- **Step 6: PASS.** On A the picture went on the delete; its viewer
  read "Image 2 of 2" after it. No frame.
