# Draw a note's attachments, in the editor and on the card

# Abstract

A note can hold an image and nothing shows it

# Context

`F078` gives a note a list of the blobs it holds and stops one being
published before its bytes are stored; `F069` gives the client the bytes
themselves. Neither draws anything. This is the half a user sees: the grid
in the editor, the grid on the card, and what a card shows while the bytes
are still arriving.

**Split on 2026-09-10**, during `F069`'s preparation. This task carried two
things - a note naming its blobs, and a note drawing them - and the first
turned out to belong with the outbox hold that `F069` could not build:

```yaml
went to F078: >-
  the `attachments` field on the note payload, the `RecordHandler` hook the
  gate asks, ADR-0028's `blobs-not-yet-stored`, the `holdsContent` rule, the
  domain operation that removes a reference, and the ADR-0026 generation
  question.
stayed here: >-
  the editor grid, the card grid, the placeholder, the control that removes
  an attachment, and ADR-0031's height contract.
```

## What the design already settles

```yaml
where they go: >-
  A grid **above the title**, in the editor and on the card alike, never
  interleaved with body text (ADR-0034). That is how Keep renders, and
  inline placement would be a product claim rather than a neutral choice.
  It is also why AppFlowy is untouched: no custom node builder, and
  `holdsContent` and `NotePreview` go on meaning what they mean.
the dimensions: >-
  `width` and `height` are on the note record, not inside the blob, so a
  card can reserve space before a byte is fetched (ADR-0034 r5). That is
  what this task lays out with, and the first download is where the true
  dimensions arrive if the two ever disagree.
the height contract: >-
  ADR-0031 makes a card's height a declared function of its content,
  predicted before the card is built, with a test asserting the prediction
  matches the laid-out height **exactly** - a tolerance was considered and
  refused. Attachments have to fit inside that, not beside it.
lazily: >-
  Blob bytes are fetched only for what is about to be drawn (ADR-0014). A
  card lays out from the dimensions and asks `F069`'s pipeline for the
  bytes; what it shows in between is this task's to decide.
```

## The collage

Keep's own rule, observed on a real note. It is one rule for both
surfaces; the only thing that differs is how much of it a card draws.

```yaml
a row: >-
  At most **three** images. Every image in a row is drawn at one common
  height, and the row is then fitted to the width available to it - so a
  row's height is `(width - gaps) / sum of the aspects in it`, and each
  tile's width is that width shared out in proportion to its aspect.
the order: >-
  **Newest first.** An image joins the current row from the right, and a
  full row pushes a new row in above it. Four images added 1, 2, 3, 4 draw
  as `[[4], [3, 2, 1]]`. It is the record's order read backwards, in rows
  of three, and the record's own order is untouched.
no clamp: >-
  A row is exactly what its aspects make it, on both surfaces. One tall
  screenshot spans the width at its full height and makes a very tall card
  and a very tall editor header; three panoramas make a hairline. Both are
  what Keep draws, and nothing is ever cropped to a bound.
what a card draws: >-
  The **first two rows** of that layout and no more - up to six images -
  and it says nothing about what it did not draw. No "+n". The editor
  draws every row.
```

## The rest

```yaml
absent bytes: >-
  A tile the device does not hold draws a flat placeholder at exactly the
  box the image will occupy, so the card's height never moves when the
  bytes arrive. `DecryptionFailure` keeps the placeholder, because a
  keyring arriving later would fix it; `BlobUnavailable` - the account no
  longer holds the blob - draws a broken glyph in the same box.
a non-image entry: >-
  Not drawn in the collage at all: ADR-0034 makes the dimensions the image
  case, and nothing can produce a non-image entry today. What a card says
  instead is **one round play icon at the head of its strip** - one icon
  whatever the count, no tap of its own, and the strip is drawn for the
  icon alone on a note with no labels. `F073` decides what a voice memo
  looks like when there is one to play.
removing one: >-
  Tapping a tile in the editor opens a full-screen viewer, swipeable
  across the note's images in the order they are drawn, whose bar removes
  the one on screen. No zoom, no share, no save. A card's tile opens the
  note, as every other part of a card does (`F050`).
where the bytes come from: >-
  An `ImageProvider` keyed on the ciphertext hash, in
  `notes/presentation/`, so Flutter's own `ImageCache` dedups the decoded
  frame across the card, the editor and the viewer.
```

**The trash is out of scope.** `TrashedNoteCard` is a fixed 220-pixel tile
with its own preview bounds, not the masonry, and a collage in it is a
redesign of that tile rather than a reuse of this work. Having the trash
reuse the ordinary card would carry this for free and is not this task.

# Goal

Show what a note holds - in the editor above the title, and on the card
above the preview - so that the pipeline `F069` built and the reference
`F078` carries become something a user can see.

# Acceptance Criteria

- The editor draws a note's image attachments as a collage above the
  title; the card draws one above its preview. Both pack at most three
  images to a row, newest first: four images added in order draw as
  `[[4], [3, 2, 1]]`.
- A row's height is what its images' declared aspects make it, on both
  surfaces, and nothing is clamped or cropped to a bound: a note holding
  one tall screenshot draws a tall card and a tall editor header.
- A card draws the first two rows and nothing for what is past them - so
  six images all fit on a card and a seventh shows the four newest. The
  editor draws every row.
- An attachment whose bytes the device does not yet hold draws a
  placeholder in exactly the box the image will occupy, and a card is
  exactly as tall before the bytes arrive as after. A blob the account no
  longer holds draws as broken rather than as a gap or an error.
- The masonry still computes a card's height before building it, and the
  prediction still matches the laid-out height exactly, with attachments
  included, over the matrix `note_card_metrics_test.dart` already runs
  (ADR-0031).
- Tapping a tile in the editor opens a viewer over the note's images, in
  the order the collage drew them; its bar removes the one on screen,
  which drops the reference and leaves the blob alone - `F078` owns the
  operation, this owns the control. A note that refuses edits offers no
  removal.
- A note holding a non-image attachment draws one round play icon at the
  head of its card's strip, whatever the count, and that strip is drawn on
  a note carrying no labels.
- A card that draws attachments still reads as a Keep card: the collage is
  above the title, never interleaved with the body.
- Every icon-only control this adds carries a `semanticLabel`, and
  `test/notes/button_names_test.dart` passes.
- `frontend/doc/architecture.md` describes what draws an attachment, and
  `frontend/doc/architecture/notes-list.md` describes what a card reserves
  for one.

# Evidence

- `doc/adr/0034-attachments-are-a-list-on-the-note-record.md` - the grid
  above the title, and why the dimensions are readable without the blob
- `doc/adr/0031-the-notes-list-computes-its-own-layout.md` - the height
  contract this has to fit inside
- `doc/adr/0014-attachments-as-content-addressed-blobs.md` - lazy fetching,
  which is what the placeholder exists for
- `frontend/lib/notes/presentation/notes_list/layout/note_card_metrics.dart`
  and `masonry_layout.dart` - the prediction and the packing
- `frontend/lib/notes/presentation/preview/note_preview_plan.dart` - the
  shape this follows: one description, measured once and handed to a view
  that measures nothing
- `frontend/lib/notes/presentation/preview/note_preview_view.dart` - what a
  card draws today
- `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart` -
  the one scrolling column the grid goes to the top of
- `F078` - the field this draws, and the operation the remove control calls
- `F072` - what will put an image on a note; it depends on this
- `F015` - the design session this came out of
