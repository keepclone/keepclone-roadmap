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

# Goal

Show what a note holds - in the editor above the title, and on the card
above the preview - so that the pipeline `F069` built and the reference
`F078` carries become something a user can see.

# Acceptance Criteria

- The editor draws a note's attachments as a grid above the title; the card
  draws them above its preview.
- An attachment whose bytes the device does not yet hold draws as a
  placeholder that resolves when the download completes, rather than as an
  error or a gap.
- The masonry list still computes a card's height before building it, and
  the prediction still matches the laid-out height exactly, with
  attachments included (ADR-0031).
- The editor offers a way to remove an attachment, which drops the
  reference and leaves the blob alone - `F078` owns the operation, this owns
  the control.
- A card that draws attachments still reads as a Keep card: the grid is
  above the title, never interleaved with the body.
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
- `frontend/lib/notes/presentation/preview/note_preview_view.dart` - what a
  card draws today
- `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart` -
  the one scrolling column the grid goes to the top of
- `F078` - the field this draws, and the operation the remove control calls
- `F015` - the design session this came out of
