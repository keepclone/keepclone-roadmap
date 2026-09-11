# Plan

# Analysis

## What exists

```yaml
the reference: >-
  `NoteAttachment` (frontend/lib/notes/domain/note_attachment.dart) carries
  `ciphertextHash`, `mime`, and nullable `width`/`height` with `isImage`
  already on it. `note_attachments_table.dart` stores one row per reference
  with a dense `position`. `NoteRepository.attachmentsOf` reads them in the
  note's own order. **Nothing about the data model changes here.**
the bytes: >-
  `BlobService.open(hash)` (frontend/lib/sync/domain/blob_service.dart)
  answers plaintext bytes: local first, a download only for what is about
  to be drawn. It throws `BlobUnavailable`, `BlobAddressMismatch` and
  `DecryptionFailure`. It is per-session and nullable behind
  `SyncModule.blobService`.
the card's read model: >-
  `NoteListItem` = `Note` + `NotePreview` (notes/domain/note_list_item.dart)
  and `Note` has no attachments. `NoteRepository._withLabelsAndPreview`
  builds it from two left-outer joins; `_groupRows` collapses the label
  fan-out back to one entry per note.
the prediction: >-
  `NoteCardMetrics._heightOf` sums margin + padding + titleGap + title row +
  `planFor(item).height` + the label strip. The memo is keyed on the whole
  `NoteListItem`, so a field added to that value is picked up for free.
  `note_card_metrics_test.dart` asserts prediction == laid-out height
  exactly over ~16 arrangements x 2 widths x 3 text scales.
the shape to copy: >-
  `NotePreviewPlan` / `NotePreviewView`: the metric measures once, hands a
  plan to a view that draws it and measures nothing. That is why the
  preview is the one part of a card not described twice (ADR-0031 rev
  2026-08-25). The collage is a second instance of exactly this.
the editor: >-
  `AppFlowyEditor(header: _Header(...))` in note_editor_screen.dart:1205 is
  one scrolling column; `_Header` is `[_AttentionStrip?, _CopyStrip?,
  _Title]`. `EditorSession` watches the note, the labels and the copy
  marks; it does not watch attachments.
```

## What has to be true

ADR-0031 point 3: the predicted height equals the laid-out height
**exactly**, no tolerance. The collage's heights come out of doubles
divided by an aspect sum, so the widget cannot be allowed to re-derive
them. Anything that lets the framework divide space - `Expanded`,
`Flexible`, `AspectRatio`, `FittedBox` - computes its own numbers and will
miss by fractions. **Every tile is a `SizedBox` at the exact `Size` the
plan worked out.**

# Implementation Strategy

## The packer

One function, run by the metric and by nothing else.

**Rows, from the record's order.** Chunk the image entries into groups of
`maxPerRow` (3) from the start, reverse each group, then reverse the list
of groups. That is the whole of "newest first, joining from the right,
new rows pushed in above":

```text
record order   1 2 3 4 5 6 7
chunked        [1 2 3] [4 5 6] [7]
each reversed  [3 2 1] [6 5 4] [7]
rows reversed  [7] [6 5 4] [3 2 1]
```

**A row's geometry.** For a row of tiles whose declared aspects are
`a_1..a_n` (`a = width / height`):

```text
available = rowWidth - gap * (n - 1)
h         = available / sum(a)
w_i       = available * a_i / sum(a)      # the last one takes the remainder
```

There is **no clamp at either end**, on either surface: a row is exactly
what its aspects make it. `w_i / h == a_i` by construction, so nothing
crops by design - a tile is drawn `BoxFit.cover` only so that a record
whose dimensions disagree with its decoded bytes crops rather than
distorts (ADR-0034 says only a buggy client can cause that).

**`w_last = available - sum(w_before)`**, so a row's tiles sum to
`available` with no subpixel remainder to overflow on.

Grid height is the sum of the row heights plus `gap * (rows - 1)`.

**One bound is the caller's.** A card takes the first two rows of the
laid-out order and draws nothing for the rest; the editor takes all of
them. That is the only difference between the two surfaces - six images
fit on a card, a seventh shows the four newest.

## Shapes that will not work

```yaml
a Row of Expanded tiles: >-
  Reads naturally and divides the row by integer flex factors, which is
  not an aspect-weighted split of a double. The prediction would be wrong
  by fractions on nearly every row - and ADR-0031 refused a tolerance.
AspectRatio or FittedBox per tile: >-
  Same failure from the other end: the tile decides its own box from a
  constraint, so the plan stops being the one description and the card is
  described twice again.
a GridView or a Wrap: >-
  Both lay out as they build, which is the thing the notes list does not
  do (ADR-0031 point 1) and cannot start doing inside a card.
scaling to the row's shortest image first: >-
  A correct way to think about the row and a redundant step to write: the
  common height cancels when the row is fitted to its width, leaving
  `available / sum(a)` whatever height it started from.
reading the real dimensions off the decoded image: >-
  It is the true size, and it arrives after the download laziness exists
  to avoid (ADR-0034, "Why the metadata is not inside the blob"). The
  record's dimensions are what lays out; the decoded image only fills the
  box it was given.
a cache of this task's own: >-
  Flutter's `ImageCache` already dedups by provider identity across every
  screen. A second cache would be a second eviction policy over a store
  whose rule is that nothing evicts (`attachments.md`).
```

## Getting the list to a card

A third left-outer join on `note_attachments` in
`_withLabelsAndPreview`, and `NoteListItem` gains the list **in the
record's order** - the reversal belongs to the packer, not to the query.

- It cross-products with the label join - 3 labels x 4 images is 12 rows
  for one note. `_groupRows` already collapses the label fan-out; the
  attachments are collected the same way and **deduped by `position`**,
  or a note draws the same image once per label.
- Drift re-runs the query when `note_attachments` is written, which is
  what makes an attached image appear under the list.
- `_withLabels` - the editor's own `watchNote` - is left alone. Its doc
  comment already states the hazard for `documents`: folding a join in
  makes the watch re-run for a column it never reads.

## Getting the list to the editor

`NoteRepository.watchAttachments(noteId)` -> `NoteService` ->
`EditorSession`, beside the three watches it already holds. The editor
needs a stream because the viewer's remove has to empty the grid under it.

## Getting bytes onto the screen

`BlobImage`, an `ImageProvider` in `notes/presentation/attachments/`,
keyed on the ciphertext hash. `loadImage` calls `BlobService.open` and
decodes once; Flutter's `ImageCache` then serves the card, the editor and
the viewer from one decode.

**Keying on the hash alone is safe.** An address is SHA-256 over bytes
sealed under a per-blob random content key, so two accounts sharing an
address means they hold byte-identical sealed blobs - the same blob. The
`==`/`hashCode` pair still has to be right, or every tile decodes its own
copy.

The three failures split two ways:

```yaml
placeholder: [not yet fetched, in flight, DecryptionFailure]
broken glyph: [BlobUnavailable]
```

`BlobAddressMismatch` is a server handing back the wrong bytes; it logs
severe and draws broken, with `BlobUnavailable`.

## The play icon

A non-image entry is not in the collage. A card whose note holds one draws
**one** round play icon as the first child of the label `Wrap`, at a size
that does not exceed a chip's, answering no tap. The strip is drawn when
`labels.isNotEmpty || holdsSomethingToPlay`, so a memo with no labels
still gets its row - and `_stripHeight` has to take its width in the first
run and its height where there are no chips to set one.

# Files to Modify

```yaml
new:
  notes/presentation/attachments/attachment_grid_plan.dart: >-
    the packer, its geometry constants, the row/tile values, the total
    height. Pure Dart over `NoteAttachment`, a width and a row bound.
  notes/presentation/attachments/attachment_grid_view.dart: >-
    the plan, drawn. `SizedBox` per tile and no measurement of any kind.
  notes/presentation/attachments/blob_image.dart: >-
    the `ImageProvider` over `BlobService.open`, keyed on the hash.
  notes/presentation/attachments/attachment_tile.dart: >-
    one tile: the image, the placeholder, the broken glyph - all three in
    the same box, and the tap that opens the viewer where there is one.
  notes/presentation/attachments/attachment_viewer.dart: >-
    the full-screen route: a `PageView` over the note's images in the
    order the collage drew them, a bar with a back and a remove, no zoom
    and no share.
  test/notes/attachment_grid_plan_test.dart: the packer's arithmetic.
  test/notes/attachment_grid_view_test.dart: the drawn boxes, the states.
  test/notes/attachment_viewer_test.dart: the swipe and the remove.

modified:
  notes/domain/note_list_item.dart: >-
    gains `attachments`, **defaulted to the empty list**. Freezed, so `==`
    stays deep and the metric's memo keeps working; needs build_runner. The
    default is what keeps `note_reorder_drag_test.dart` and
    `notes_list_state_test.dart` - which construct the value and have
    nothing to do with attachments - out of this diff.
  notes/data/note_repository.dart: >-
    the third join, the dedup by position in `_groupRows`,
    `_groupByListItem`, and `watchAttachments`.
  notes/domain/note_service.dart: `watchAttachments` forwarded.
  notes/domain/editor_session.dart: >-
    a fourth watch, and the list exposed to the screen.
  notes_list/widgets/note_card.dart: >-
    `NoteCardGeometry` gains the card's own two numbers - the gap above the
    title row and how many rows a card draws - and the play icon's box. The
    card draws the collage and the strip's leading icon.
  notes_list/layout/note_card_metrics.dart: >-
    an `attachmentsFor(item)` plan beside `planFor`, the grid term and its
    gap in `_heightOf`, and the icon's width and height in `_stripHeight`.
  notes_list/notes_list_screen.dart: `_cardFor` passes the collage plan.
  note_editor/note_editor_screen.dart: >-
    `_Header` draws the grid between the strips and `_Title`, at the
    editor's width from a `LayoutBuilder`, with every row drawn.
  test/notes/note_card_metrics_test.dart: the matrix gains attachment cases.
  test/notes/button_names_test.dart: >-
    **the viewer is added to the screens it walks.** That test names the
    screens it imports and walks what each publishes; a new screen that is
    not in the list passes it without ever being looked at, which would
    make the acceptance criterion vacuous.
  test/notes/note_card_test.dart, notes_list_screen_test.dart,
  note_editor_screen_test.dart, note_service_test.dart,
  note_attachments_test.dart: whatever the new field and the new rows oblige.

docs:
  frontend/doc/architecture/attachment-grid.md: >-
    new page: the row rule and the order, why a tile is a `SizedBox`, what
    a card bounds, the provider and its key, the four states of a tile,
    and the viewer.
  frontend/doc/architecture.md: a row for it, under "The app".
  frontend/doc/architecture/notes-list.md: >-
    the grid as a term in the prediction, and the strip's leading icon.
  frontend/doc/architecture/attachments.md: >-
    "What is not here" no longer says nothing draws an attachment.
  frontend/doc/slices/notes/notes.md: what this slice now does with a blob.
  doc/adr/0034-...md: `built_note`, and the closing line of "Relations".
```

# Task Checklist

1. Baseline: `fvm flutter analyze` and `fvm flutter test` before the first
   edit, so every gate line below has a known starting verdict.
2. `NoteListItem.attachments`; `build_runner`; the third join, the dedup by
   position, and `watchAttachments` in `NoteRepository`; forward it through
   `NoteService`. Repository tests for the fan-out and the order.
3. `AttachmentGridPlan` and its geometry, with the row bound supplied by
   the caller. Unit-test the arithmetic and the order before any widget
   exists.
4. `BlobImage`, `AttachmentTile`, `AttachmentGridView`.
5. `NoteCardGeometry`'s new numbers; the grid term and the strip's icon in
   `NoteCardMetrics`; both drawn in `NoteCard`; `_cardFor` hands the plan
   over. Extend the matrix.
6. `EditorSession`'s fourth watch and the grid in `_Header`.
7. The viewer, its swipe and its remove; `NoteService.detach` is called and
   nothing else is.
8. Docs, in the same pass: the new page, the index row, `notes-list.md`,
   `attachments.md`, the slice page, and ADR-0034's `built_note`.
9. The gate below.

# What has to be proven

Claims, not recipes. How each is isolated is the executor's to design.

```yaml
the prediction:
  - the predicted height equals the laid-out height exactly for a card of
    one image, two, three, four, six and seven - the seventh drawn nowhere
  - and for a very tall image, which makes a card taller than the screen
  - and for three very wide ones, which make a row a hairline
  - and for a note whose only content is an attachment
  - and for a non-image attachment with no labels, and with three
  - all of it at both column widths and all three text scales the matrix
    already runs
the box does not move:
  - a card whose bytes have arrived is exactly as tall as the same card
    whose bytes have not
  - a tile that fails is exactly as tall as one that succeeded
the packer:
  - four images added in order draw as [[4], [3, 2, 1]]
  - a row's tiles sum to exactly the width the row was given
  - a card draws the first two rows of that order and the editor draws all
    of them, so six images fit on a card and a seventh shows 7, 6, 5, 4
  - no row is bounded: the same note draws the same row heights in the
    editor as on a card of the same width
the provider:
  - two cards drawing one hash ask the pipeline once
  - each of the three failures draws the state the decision assigns it
the control:
  - the viewer opens at the tile that was tapped, and swipes in the order
    the collage drew them
  - removing in the viewer drops the reference and leaves the blob row
  - a note that refuses edits offers no removal
  - a tap on a card's tile opens the note, not the viewer
  - every control the viewer publishes carries a name, and the editor's
    tappable tile publishes one too - an image that opens a screen is a
    control, whatever it is drawn as
```

# Boundaries

Named because nothing else in the repository records them.

```yaml
the packing and the adapter: >-
  `masonry_layout.dart`, `masonry_grid_delegate.dart` and `_indexOfNote`
  are not opened. What changes is one more term in a card's height, never
  how heights are packed.
the preview: >-
  `preview/note_preview_plan.dart`, `note_preview_view.dart` and
  `domain/note_preview.dart` are not opened. The collage is a new row
  above the title, not a change to the one below it.
the trash: >-
  `presentation/trash/` is not touched. `TrashedNoteCard` is a fixed
  220-pixel tile with its own bounds; a collage in it is a redesign, and
  having the trash reuse the ordinary card is not this task.
the conflict review: >-
  `conflict_review_screen.dart` reads `item.preview.plainText` and nothing
  else. The new field is inert there and stays inert.
the record's order: >-
  `attachmentsOf`'s `ORDER BY position` and `position` itself are not
  touched. Newest-first is how the collage draws, worked out in the plan;
  a query that sorted for it would rearrange somebody's photographs.
the record and the pipeline: >-
  `note_attachment.dart`, `note_attachments_table.dart`, the drift schema,
  `NoteService.attach`/`detach`, `NoteRecordHandler.blobsIn`, `holdsContent`
  and everything under `sync/domain/blob_*` are F078's and F069's. This
  task calls `open` and `detach` and changes neither. **No migration.**
the editor's own note watch: >-
  `_withLabels` is not given the attachment join. Its sibling's doc comment
  says why: a watch that re-runs per keystroke for a column it never reads.
the document: >-
  no custom AppFlowy node builder, no change to
  `noteBlockComponentBuilders`. ADR-0034 keeps attachments out of the
  document, and that is the decision AppFlowy staying untouched rests on.
a card is not a control panel: >-
  no tap target on a card's tile and none on the play icon. `F050` took
  the controls off a card and a tap anywhere on one opens the note.
putting an image on a note: >-
  no picker, no camera, no gallery, no change to `add_to_note_sheet.dart`.
  That is `F072`, which depends on this.
the tolerance: >-
  the height assertion stays exact. If a case cannot be made exact, say so
  and stop - ADR-0031 point 3 refused a tolerance because it hides the
  next drift as well as the current one.
```

# Definition of done

```sh
cd frontend && fvm dart run build_runner build --delete-conflicting-outputs
cd frontend && fvm dart format .
cd frontend && fvm flutter analyze        # no issues
cd frontend && fvm flutter test           # all green
cairn arch check                          # no new cross-slice edge
```

Narrow lines, each about this change and nothing else:

```sh
# the collage view measures nothing and stretches nothing
grep -rnE "Expanded|Flexible|AspectRatio|FittedBox|LayoutBuilder|TextPainter" \
  frontend/lib/notes/presentation/attachments/attachment_grid_view.dart
# -> nothing

# the list's layout never learns what an image is
grep -rnE "BoxFit|ImageProvider|Image\(" \
  frontend/lib/notes/presentation/notes_list/layout/
# -> nothing

# one decode path, and it is the provider
grep -rn "MemoryImage" frontend/lib/notes/
# -> nothing

# ADR-0031's refused tolerance is still refused
grep -rnE "closeTo|moreOrLessEquals|within\(" \
  frontend/test/notes/note_card_metrics_test.dart
# -> nothing

# the boundaries above, mechanically
git diff --stat -- frontend/lib/notes/presentation/trash/ \
  frontend/lib/notes/presentation/preview/ \
  frontend/lib/notes/presentation/notes_list/layout/masonry_layout.dart \
  frontend/lib/notes/presentation/notes_list/layout/masonry_grid_delegate.dart
# -> nothing

# the doc that claimed nothing draws one no longer does
grep -n "Nothing draws an attachment" frontend/doc/architecture/attachments.md
# -> nothing

# the new screen is actually walked for icon-only controls
grep -c "attachment_viewer" frontend/test/notes/button_names_test.dart
# -> 1 or more
```

`backend/./gradlew test` is not a gate here: nothing in this task crosses
the wire, and the server neither reads nor learns anything new.

# Risks

```yaml
- risk: the framework divides the row instead of the plan
  shows_as: the matrix test off by fractions, or cards overlapping on screen
  guard: the first grep above, and the matrix itself
- risk: a row's widths sum past the width it was given
  shows_as: an overflow stripe in a widget test
  guard: w_last takes the remainder rather than being computed from h
- risk: the reversal is applied twice, or in the query
  shows_as: four images drawing as [[1], [2, 3, 4]], or the record's order
    changing under a round trip
  guard: the claim that four images draw as [[4], [3, 2, 1]], and a
    repository test that `attachmentsOf` still answers in record order
- risk: the card's two-row cap is taken before the rows are reversed
  shows_as: a card showing the oldest images instead of the newest, which
    nothing about the height prediction would catch
  guard: the claim that a seventh image shows 7, 6, 5, 4
- risk: the label join multiplies the attachments
  shows_as: a note with three labels drawing each image three times
  guard: dedup by position in `_groupRows`, and a repository test with both
- risk: the image animates in at a size of its own
  shows_as: the matrix passing on a cold card and failing on a warm one
  guard: the tile's box is fixed by the plan; the image fills it or nothing
- risk: a provider built over a stale per-session `BlobService`
  shows_as: placeholders that never resolve after signing out and back in
  guard: the service is read where it is used, never captured at build
- risk: the provider's == is wrong
  shows_as: every card decoding its own copy; memory, not a failed assert
  guard: the claim that two cards drawing one hash ask the pipeline once
- risk: the strip's height arithmetic with an icon and no chips
  shows_as: the matrix failing only on the play-icon-without-labels case
  guard: that case is in the matrix
```
