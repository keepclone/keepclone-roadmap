# Result — F116

## Commit

```text
feat(notes): give a note its pictures: the picker, the collage, the viewer

F104 put pictures in the core end to end and no shell could add one or
show one. A person now adds pictures from the gallery or the camera,
sees them above the title and at the top of the card, opens one full
screen to swipe, zoom and delete it, and each wears the mark the old
client drew while the account does not hold it: not uploaded yet,
waiting for space, too large to upload.

The shell measures a picture with the platform decoder and hands the
bytes over with their numbers; the caps, the type and the address stay
in the core, and a refusal is said from its typed answer. A refusal
that wrote nothing is answered, not reconciled. The collage's packing
moves into a pictures slice the card and the editor share, and the
sync presence is handed across every push, because a pushed route is
not under SyncRunning.

A tile decodes at the width of its box, since a list of picture notes
decoded at full size outgrows the image cache. A mark, a heading or a
picture now runs the reconcile once answered: one refused, or another
device's edit landing meanwhile, waited for the next keystroke.

Closes F116
```

Final: `76ed6dd` on `review/F116`, one commit on `3aaf64e` (the
executor's `a310ce4` rebased, with the review's changes amended in, then
rebased again over B076, B092, B093 and F132; `40-log.md`, "Review").

## Summary

A new slice, `mobile/lib/notes/pictures/`, and three surfaces over it:

- **The picker.** `PicturePicker` (port) and `DevicePicturePicker`, the
  one file naming `image_picker`, asking for a bounded copy (2560 px,
  quality 88). Each picture is measured by `measurePicture` — the
  header through `ImageDescriptor`, no frame — and a picture the decoder
  cannot read is refused before the core is asked. `attachPictures`
  attaches a pick one by one and answers one sentence.
- **The collage.** `AttachmentBoxPlan` moved from `list/layout/`
  unchanged but for its import; `AttachmentGrid` draws it in the editor,
  edge to edge above the title; the card's `ReservedAttachmentBoxes`
  fills each reserved box with an `AttachmentTile`. A tile draws the
  picture, a flat placeholder, or the broken glyph (`blobDeleted`,
  `blobAddressMismatch`), and the delivery mark in its corner.
  `BlobImage` keys Flutter's image cache on the hash; `PictureArrivals`
  makes a tile named by `AttachmentsArrived` evict and load again.
- **The viewer.** Full screen, pager in collage order, zoom, Delete
  that asks, captions for "waiting for space" and "too large"; rebuilt
  from the open editor, closing when nothing is left.

Where to look first: `open_note_editor.dart` (`attachPicture`,
`removeAttachment`, `_picture` — the only change to the editor's view
state, beside `_operation`), `delivery_mark.dart` (the one join),
`picture_arrivals.dart` (the eviction), and the push hand-over in
`notes_list_screen.dart` and `note_pictures.dart`.

## Changes

```yaml
mobile/pubspec.yaml, pubspec.lock:    image_picker ^1.2.3, with its reason
lib/notes/pictures/attachment_box_plan.dart:   moved from list/layout/, import line only
lib/notes/pictures/attachment_grid.dart:       the Column of Rows; picturesInCollageOrder
lib/notes/pictures/attachment_tile.dart:       one box, its three states, its mark
lib/notes/pictures/blob_image.dart:            the provider; drawsBroken, reportBroken
lib/notes/pictures/picture_arrivals.dart:      AttachmentsArrived; RedrawnOnArrival
lib/notes/pictures/picture_source.dart:        core, arrivals, presence
lib/notes/pictures/delivery_mark.dart:         markOf, the badge, the caption, the words
lib/notes/pictures/attachment_viewer.dart:     the viewer
lib/notes/pictures/attach_pictures.dart:       the loop and the one sentence
lib/notes/pictures/picking/:                   Picked, the port, the device picker, the measurement
lib/notes/editor/note_pictures.dart:           NoteCollage, openPictureViewer, addPictures
lib/notes/editor/note_editor_screen.dart:      takes presence and picker; mounts PictureSource;
                                               collage above the title, padding moved below it;
                                               the trash's tap skips the collage
lib/notes/editor/open_note_editor.dart:        attachments, attachPicture, removeAttachment
lib/notes/editor/widgets/editor_bottom_bar.dart: Take photo and Add image call back
lib/notes/list/notes_list_screen.dart:         mounts PictureSource; hands the presence to the editor
lib/notes/list/widgets/note_card.dart:         import; the reserved box's fill is the tile
lib/notes/list/layout/note_card_metrics.dart:  import
```

Nothing under `mobile/lib/core/`, `core/`, `mobile/packages/`,
`mobile/test/support/`, `mobile/android/` or `frontend/` changed, and
none of F132's checklist body, row or drag files.

## Tests

- `fvm dart format .`: 0 changed on a second run. `fvm flutter
  analyze`: no issues. `fvm flutter test`: 1266 passed (baseline 1207); 1274 after
  review; 1307 on `3aaf64e`.
  `cairn arch check`: exit 0, the baseline's 10 core notices and no
  more.
- The gate's greps: one `keepclone_core` import; one file naming
  `image_picker`; no cap, magic bytes or `sha256`; the F112 slot comment
  gone; no `F116` in `editor_bottom_bar.dart`; no `Timer` or
  `transferPass` in the slice; `mobile/lib/core` unchanged;
  `notesWithPicturesTooLarge` read nowhere under `lib/notes`.
- 59 new tests: `test/notes/pictures/` (the loop and its sentences,
  both caps, the measurement over a real PNG and over garbage, the
  packing order, the grid's exact boxes, every tile state, the three
  marks and too-large winning, an arrival naming two of three tiles, a
  picture drawn from real bytes, the viewer's pager, zoom, delete and
  captions), `test/notes/editor/note_pictures_test.dart` (Add image and
  Take photo end to end, the declined camera, the decoder's refusal, both
  caps without a reconcile, a session refusal that does reconcile, the
  collage's place, delete through the viewer, the trashed note's viewer,
  the waiting mark from a handed presence, and D14: a delivery-only
  `NoteChanged { Remote }` under a composing region redraws the mark and
  writes nothing to the platform) and
  `test/notes/list/notes_list_pictures_test.dart` (the card's mark, a
  `ViewChanged` moving it at the same size, the waiting mark on the
  editor the list pushes). `note_card_metrics_test.dart` is untouched
  and green. Each rule the tests pin was broken on its own first; the
  list is in `40-log.md`.
- **Not yet checked on a device.** The six by-hand checks of
  `30-plan.md`, plus the three below, need a phone and a stack.

By hand, still owed:

| # | What must be shown |
|---|---|
| 1–6 | the plan's table: gallery, camera, second device, viewer, `[[4],[3,2,1]]`, the mark going mid-word under SwiftKey |
| 7 | a portrait camera photo lays out portrait on both devices (the picker copies the rotation tag and the decoder applies it; pinned on the host engine, not yet on a phone) |
| 8 | a HEIC from the gallery attaches (the bound re-encoded it as JPEG) |
| 9 | swipe and pinch do not fight in the viewer; a zoomed picture pans; after deleting a zoomed picture the next one still swipes |
| 10 | a list of many picture notes scrolls without the memory climbing (tiles decode at their box's width) |

## Documentation

- New: `mobile/doc/architecture/pictures.md` (the surface and three
  traps: a photo's shape is the decoder's answer (rewritten in review), the failed load in the cache, the pushed
  route outside `SyncRunning`), `mobile/doc/slices/pictures/` (page and
  `meta.yml`).
- Updated: `mobile/doc/architecture.md` (index row, tree, closing
  paragraph), `mobile/doc/slices/README.md` (row),
  `slices/editor/` and `slices/list/` (edges to `pictures` and `sync`,
  pages), `architecture/editor.md` (the shape), `architecture/
  notes-list.md` (what the card reserves and who fills it).
- Left alone: `slices/app/app.md`'s "F111 through F116", which is about
  the route history, and `frontend/`.

## Follow-up

For the lead, not filed:

- **Undo after deleting a picture.** `RemoveAttachment` is an undoable
  document edit in the core, while the account frees the blob in the
  same call (`write_note_removing_blob`). The editor's Undo after a
  viewer Delete puts the entry back, with bytes that may be gone. Keep's
  delete has no undo. A core question.
- `OpenNoteEditor._operation`'s stalled reconcile: fixed in review, in
  the mark and heading path (`_styled`) and in `_picture`'s success path.
- The card's collage sits inside the card's 12 dp padding; Keep draws
  it to the card's edges. Left as `F112` built it (Boundaries).
- A card decoding each picture at full size: fixed in review
  (`ResizeImage` at the box's width).
- Plan defects: the gate line `grep "the pictures to F116"` could not
  fail at baseline, and `trash_screen.dart` does not exist; both
  corrected in `30-plan.md` in review.
- `mobile/CLAUDE.md` says log through `package:logging`, which this tree
  does not have; the slice logs with `dart:developer` (no dependency
  was allowed). A rule and a tree that disagree.
- A pick whose file cannot be read at all (`readAsBytes` throwing in
  `DevicePicturePicker`) fails the whole pick as "could not be opened"
  rather than that one picture; untestable without the plugin, and
  rare.

## Device check, 2026-09-24, build 044e912

Walked by the maintainer on a Galaxy S23, with the emulator as the second device.

- Step 1: pass. The card's collage sits inside the card's padding, where Keep draws it to the card's edges; filed as B108.
- Steps 2 to 5: pass.
- Step 6: pass. The tile shows the cloud icon, not the words "Not uploaded yet". The old client drew the same icon, with the words only as the accessibility label, so no task was filed for it. The sync screen says nothing about the picture waiting to go out; filed as B107.
- Steps 7 to 9: pass.
- Step 10: skipped, and accepted.
