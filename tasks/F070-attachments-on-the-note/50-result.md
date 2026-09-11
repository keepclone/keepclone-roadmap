# Result

## Commit

```text
feat(notes): draw what a note holds, on the card and in the editor

A note could hold a picture and nothing showed it. The grid above the
title is Keep's own collage — three to a row, newest first, no clamp at
either end — and one rule serves both surfaces: a card draws its first
two rows and says nothing about the rest, the editor draws every row.

It lays out from the dimensions on the record and never from a byte, so
a card reserves the space before anything is fetched and is exactly as
tall before the download as after. Every tile is a SizedBox at the box
the plan worked out: a flexible child would let the framework divide the
row by its own numbers, and ADR-0031 refused a tolerance for that.

Tapping a tile in the editor opens a viewer over the note's pictures in
the order they were drawn, whose bar drops the reference and leaves the
blob. A card's tile answers no tap, as nothing on a card does.

Closes F070
```

## Summary

The reading end of ADR-0034. `F078` gave a note a list of the blobs it holds
and `F069` gave the client the bytes; neither drew anything. This draws them:
a collage above the title on the card and in the editor, a placeholder in
exactly the box a picture will fill while its bytes are elsewhere, a broken
glyph for a blob the account no longer holds, and a full-screen viewer whose
bar takes one off the note.

**Where to look first:** `attachment_grid_plan.dart` is the whole geometry and
the whole order; everything else draws what it says. `note_card_metrics.dart`
is where the collage becomes a term in a card's predicted height, and
`note_card_metrics_test.dart` is what holds that exact.

## Changes

```yaml
new — frontend/lib/notes/presentation/attachments/:
  attachment_grid_plan.dart: >-
    the packer: the record's order read backwards in rows of three, a row
    fitted to its width by its aspect sum, the exact box per tile, and the
    stacked height. Plus `attachmentsInCollageOrder`, the same order with no
    width, which is what a pushed route is handed.
  attachment_grid_view.dart: >-
    that plan, drawn. `SizedBox` per tile and no measurement of any kind.
  attachment_tile.dart: >-
    one tile and its four states — the picture, the placeholder, the broken
    glyph, and the tap that opens the viewer where there is one — all in the
    same box.
  blob_image.dart: >-
    an `ImageProvider<String>` over `BlobService.open`, keyed on the blob's
    address so `ImageCache` decodes once for every surface. Plus the split
    that says which failures are a picture that may still arrive.
  attachment_viewer.dart: >-
    the full-screen route: a `PageView` in the collage's order, a bar that
    removes the one on screen, and a close when the last one goes.

modified — frontend/lib/notes/:
  domain/note_list_item.dart: >-
    gains `attachments`, defaulted to empty so every value built outside the
    query means what it says.
  data/note_repository.dart: >-
    the third join, both fan-outs collapsed in `_groupRows` — labels by id,
    attachments by `position` — and `watchAttachments`.
  domain/note_service.dart: `watchAttachments` forwarded.
  domain/editor_session.dart: >-
    a fourth watch and `detachBlob`, so removing one empties the grid under
    the viewer and closes it when the last goes.
  presentation/notes_list/widgets/note_card.dart: >-
    `NoteCardGeometry` gains the gap above the title, the two-row bound and
    the play icon's box; the card draws the collage and the strip's leading
    icon.
  presentation/notes_list/layout/note_card_metrics.dart: >-
    `attachmentsFor`, the grid term in `_heightOf`, and `_stripHeight`
    rewritten to walk the `Wrap`'s runs rather than multiply a count.
  presentation/notes_list/notes_list_screen.dart: >-
    `_cardFor` hands over the plan and a closure over `SyncModule`.
  presentation/note_editor/note_editor_screen.dart: >-
    `_Header` draws the grid between the strips and the title at the width a
    `LayoutBuilder` gives it, every row; `_openAttachment` pushes the viewer
    rebuilt from the session.
```

## Tests

```yaml
baseline (before the first edit):
  fvm flutter analyze: No issues found
  fvm flutter test:    All tests passed, 2091
  cairn arch check:    no findings

after:
  fvm dart run build_runner build --delete-conflicting-outputs: 146 outputs
  fvm dart format .:   342 files, 0 changed
  fvm flutter analyze: No issues found
  fvm flutter test:    All tests passed, 2232
  cairn arch check:    no findings
```

The seven narrow lines in the plan's gate all answer as it required: the view
names none of the six measuring widgets, `notes_list/layout/` names neither
`BoxFit` nor an `ImageProvider`, nothing under `notes/` uses `MemoryImage`,
the matrix test carries no tolerance matcher, the five boundary paths have an
empty diff, `attachments.md` no longer says nothing draws one, and
`button_names_test.dart` imports the viewer.

```yaml
new:
  attachment_grid_plan_test.dart (24): >-
    the order — four images as [[4], [3, 2, 1]], seven as three rows, the
    record's own order untouched; the bound — six on a card, a seventh
    showing 7, 6, 5, 4, the editor drawing all of them, and the shared rows
    exactly as tall on both; the geometry — a row summing to exactly its
    width over four aspect sets, a tile keeping its own aspect, a tall
    screenshot, three panoramas; what is drawn nowhere; and that the
    width-free order the viewer is handed agrees with the plan's, tile for
    tile.
  attachment_grid_view_test.dart (14): >-
    every tile the size the plan gave it, the grid the height it said, a row
    of three laid out to exactly its width; a grid whose bytes arrived
    exactly as tall as one whose have not and as one that failed; each of
    the four failure states drawing what the decision assigns it; a tile
    answering a tap only where there is something to open; and — over a real
    `BlobService`, a real seal and a real decode — two tiles on one address
    asking the pipeline once.
  attachment_viewer_test.dart (9): >-
    opening on the picture that was tapped, swiping through the list,
    removing shortening it, removing the last one closing the screen, a note
    that refuses edits offering no removal; and through the editor: the tap
    that opens it, the removal that drops the note's reference while the blob
    row stays, and a trashed note with no remove control.

extended:
  note_card_metrics_test.dart: >-
    fourteen attachment arrangements added to the matrix — one, two, three,
    four, six and seven pictures, a tall screenshot, three panoramas, a note
    whose only content is a picture, pictures under a wrapped title with the
    marker and three labels, and four play-icon cases including the one with
    no labels to hang it on. All of them at both column widths and all three
    text scales, asserting the predicted height equals the laid-out height
    exactly.
  note_card_test.dart: >-
    the collage above the title, a tile answering no tap of its own, and the
    play icon drawn once whatever the count.
  note_attachments_test.dart: >-
    what the list query answers — the blobs on the item, in the record's
    order, and a note with three labels drawing each picture once rather than
    three times.
  button_names_test.dart: >-
    the viewer added to the screens it walks, with the removal on, and the
    editor's tappable tile beside it.

by hand: >-
  none. Nothing here crosses the wire, so `backend/./gradlew test`,
  `smoke_test.py` and `test_live/` are unaffected; the golden path does not
  touch an attachment.
```

## Documentation

```yaml
new:
  frontend/doc/architecture/attachment-grid.md: >-
    the row rule and the order, the arithmetic, why every tile is a
    `SizedBox`, why it lays out from the record and never from a byte, the
    four states of a tile, one decode keyed on the address, what a tap does
    on each surface, how the list gets the pictures to a card, and why the
    trash draws none of it.

updated:
  frontend/doc/architecture.md: a row for it, under "The app".
  frontend/doc/architecture/notes-list.md: >-
    the two new pieces in the table, the collage in the draw order, the plan
    as the second thing not described twice, and two sections — what a card
    reserves for a picture, and the strip's leading icon with the run
    arithmetic it forced.
  frontend/doc/architecture/attachments.md: >-
    "What is not here" no longer says nothing draws one; a "What draws one"
    section above it hands off to the new page.
  frontend/doc/slices/notes/notes.md: >-
    the new directory in the layout, and what this slice now does with a
    blob.
  doc/adr/0034-...: >-
    `built_note` and the closing line of "Relations": the reading end is
    built, the producing end is not.

traps recorded:
  persistence.md: >-
    "Two one-to-many left joins in one query multiply each other" — the
    silent one: the query works and the counts are wrong.
  testing.md: >-
    "A widget that animates forever makes `pumpAndSettle` time out", and
    "Decoding an image needs `tester.runAsync`". Both cost real time here.

deliberately left alone:
  doc/toolbox.md: no command was added, so no row is owed.
  frontend/doc/architecture/trash.md: >-
    the trash draws no collage and this changed nothing about it; the reason
    is on the new page instead.
```

## Follow-up

```yaml
- id: F072
  what: >-
    putting a picture on a note. There is still no picker, no camera and no
    gallery, so the only way a reference reaches a note today is a record
    from another device. It depends on this and is unblocked by it.
- id: F073
  what: >-
    what a voice memo looks like when there is one to play. The card's play
    icon says a note holds something and answers no tap; that task decides
    what tapping it should do, and where.
- what: >-
    the trash's collage. `TrashedNoteCard` is a fixed 220-pixel tile with its
    own preview bounds and draws none of this, which was the plan's boundary.
    Having the trash reuse the ordinary card would carry it for free and is a
    task of its own.
- what: >-
    the orphan sweep. Detaching drops a reference and leaves the blob, so an
    account accumulates bytes nothing names until the collection task lands
    (ADR-0014).
