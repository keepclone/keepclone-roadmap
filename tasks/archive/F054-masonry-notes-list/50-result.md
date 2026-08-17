# Result — F054

# Commit

```text
feat(notes): let the notes list work out where its cards go

Every card got the same box whatever it held, so a one-line note took as
much room as a ten-line one, and the two rules the card most needed --
a title that wraps for as long as it takes and a body of up to ten lines
-- were unrenderable inside a fixed tile. The list now predicts each
card's height from what it will draw, packs the cards into the shortest
column, and hands that geometry to a stock SliverGrid, so it stays lazy,
its scroll extent is exact, and the packing is a value later work can ask
where a card is.

The prediction is asserted against the laid-out card across a matrix of
content at two widths and three text scales, because the card is now
described twice and the runtime symptom of drift is cards drawn on top of
each other.

Closes F054
```

# Summary

The notes list is a masonry it computes for itself. Four pieces, in
dependency order:

| Piece | What it does |
|---|---|
| `NoteCardGeometry` (in `note_card.dart`) | every number a card's height is made of, in one place both the widget and the metric read |
| `NoteCardMetrics` | how tall one card will be, at a column width and a text scale, memoized per note |
| `MasonryLayout` | packs heights into the shortest column; rects, the exact extent, and the index range an offset can see |
| `MasonryGridDelegate` | four methods forwarded, so a stock `SliverGrid` renders it |

`_NotesBody` split: the `ValueListenableBuilder<SyncStatus>` stayed where it
was, and a new stateful `_NotesMasonry` below it owns the layout and rebuilds
it only when something that can move a card moves — never in `build`.

**The card's two text rules landed with it**, because a fixed tile could not
show either: the title lost its `maxLines` and its ellipsis entirely and now
wraps for as long as it takes, and the body goes to ten wrapped lines and
ellipses the tenth. Flutter's line breaker prefers word boundaries and splits
a word only when one word is wider than the column, with no workaround
needed.

`mainAxisExtent` and `noteCardTileExtent` are gone from
`notes_list_screen.dart`. No new dependency.

## The prediction holds exactly

72 cases — 12 arrangements × 2 column widths (162 and 380) × 3 text scales
(1.0, 1.5, 2.0) — assert the predicted height **equals** the laid-out card's.
No tolerance was needed anywhere.

Getting there took three things that are now written down:

- **A `Chip`'s outline is layout, not paint.** `Ink` pads its child by the
  decoration's `dimensions`, which for a one-pixel `BorderSide` is
  `EdgeInsets.all(1)` — so a chip is 2 pixels wider and taller than
  Material's own arithmetic accounts for. Predicted 144.5×28 against a
  measured 146.5×30 until that was found: one chip row of error on a card.
- **Material's defaults cannot be predicted, so the card stopped using
  them.** `Card.margin` and the chip's `padding`, `labelPadding`, `side` and
  `visualDensity` are now set on the widgets from `NoteCardGeometry`. The
  look is unchanged at every scale tested; a Flutter release can no longer
  move the card without moving the prediction with it.
- **`_kChipHeight` (32) is private and had to be mirrored.** It is the one
  Flutter constant the metric copies, and the matrix test is what notices if
  a release moves it.

## One defect found on a device, and fixed

The first pass shipped a card that overflowed by 179 pixels on the emulator
with every test green. Worth reading, because the cause is not about this
layout.

**`NoteCardMetrics` keyed its memo on the note's id and `updatedAt`**, using
the timestamp as a proxy for "the title and the preview". It is not one:
`NoteService.recordTransaction` writes the *document* row and never touches
the note row, which is the editor's own separation and the reason the list
can stay off the document blobs. So typing a body changes `item.preview`
while `note.updatedAt` stands still, the key does not move, and the card
keeps the height it had when the note was empty.

The key is now the content that was measured — a record of the
`NoteListItem` itself, the strip's entries and the marker. `NoteListItem` is
a freezed value, so it compares by content and the key costs a reference
rather than a copy of the preview.

**The tests missed it three ways over**, which is the part worth fixing
properly: the memo test that existed bumped `updatedAt` when it lengthened
the preview, so it exercised the case the key *did* handle; the prediction
matrix measures each case once and never reaches the memo; and nothing drove
a document write landing under a list already on screen. All three are
covered now, each watched failing against the old key first — the boundary
test reports `A RenderFlex overflowed by 180 pixels`, against the 179 on the
device.

The lesson went to `things-that-bit-us.md` rather than staying here:
`notes.updated_at` looks like a content version and is not one, and anything
caching per note off it is stale for the commonest edit there is.

## Two departures from `20-prompt.md`

Both deliberate, both in `40-log.md` with their reasoning.

- **`MasonryChildDelegate` was written and then deleted.** It looked
  necessary for the exact-extent criterion, because a stock
  `SliverChildBuilderDelegate` declines to estimate and the element then
  extrapolates from the children on screen. `SliverGrid` overrides that
  fallback with
  `gridDelegate.getLayout(constraints).computeMaxScrollOffset(...)`, so the
  exact extent was already arriving from the grid layout and the subclass
  was dead weight in the render path. The list is a plain
  `GridView.builder`.
- **The attention markers are a recompute trigger.** The prompt lists items,
  column count, width and text scale. A marker takes 22 pixels off the
  title's width, which is enough to wrap it onto another line and make the
  card taller than the layout says — so `_NotesMasonry` sits below the
  `ValueListenableBuilder` and takes the messages as an input.

One smaller change the task did not name: the marker's row went to
`CrossAxisAlignment.start`. Centring an 18-pixel icon against a title of six
lines puts it nowhere useful.

`masonry_layout_test.dart` uses `package:flutter_test` rather than
`package:test`, which the plan called for: `package:test` is not a dev
dependency of `frontend/` and every unit test in this repo imports
`flutter_test`, which re-exports it. Following the repo rather than adding a
dependency. The file still has no widget in it.

# Changes

| File | Change |
|---|---|
| `notes_list/layout/masonry_layout.dart` | new; the packing, the rects, the exact extent, the two index bounds |
| `notes_list/layout/note_card_metrics.dart` | new; one card's height, memoized per note |
| `notes_list/layout/masonry_grid_delegate.dart` | new; the `SliverGridLayout` adapter |
| `notes_list/notes_list_screen.dart` | new stateful `_NotesMasonry`; `mainAxisExtent` and `noteCardTileExtent` out |
| `notes_list/widgets/note_card.dart` | new `NoteCardGeometry`; title unbounded, body at ten lines; Material's defaults made explicit |
| `test/notes/masonry_layout_test.dart` | new; 15 cases over the model alone |
| `test/notes/note_card_metrics_test.dart` | new; the 72-case prediction matrix, plus the three things the memo's key has to separate |
| `test/notes/note_card_test.dart` | the two fixed-extent tests replaced by the card's own height, title and body rules |
| `test/notes/notes_list_screen_test.dart` | shorter card, a body edit growing its card, title in full, reflow on text scale, laziness, and the two extent tests |
| `doc/adr/0031-...md`, `doc/adr/README.md` | the decision, the refusal of the package, and the index row |
| `frontend/doc/architecture/notes-list.md`, `architecture.md` | the new page and its link |
| `frontend/doc/architecture/things-that-bit-us.md` | the chip outline, the free exact extent, and the 600-pixel test window |
| `frontend/doc/architecture/editor.md` | the preview's paragraph now links the page that consumes it |

Untouched, as the task asked: the cubit, the repository, the service, the
editor, and `trash_screen.dart` with its own fixed-extent grid.

# Tests

```
fvm flutter analyze   # No issues found
fvm dart format .     # 250 files, 0 changed
fvm flutter test      # 1030 passed
```

Several tests were checked against a deliberately broken implementation
rather than trusted:

- the extent test with `estimateMaxScrollOffset` returning null — it did
  **not** fail, which is what uncovered the redundant delegate, and is why a
  second test now scrolls to the end and checks the deepest card sits flush
  against the padding. That one fails when `computeMaxScrollOffset` is off
  by 50.
- the four memo tests, against the old `updatedAt` key. The unit one fails
  at `80.0` and the boundary one reports the device's own overflow.
- the card overflow regression, whose first red run turned out to be a
  bounded test window rather than a bad prediction.

# Documentation

- `doc/adr/0031-the-notes-list-computes-its-own-layout.md` — Client,
  Accepted, built. Carries the refusal of `flutter_staggered_grid_view` and
  the library table over from the task, since that is long-term knowledge
  and this directory is not.
- `frontend/doc/architecture/notes-list.md` — the four pieces, the two
  properties `RenderSliverGrid` rests on, what keeps the two descriptions of
  a card together, when the layout is recomputed and what the memo may key
  on, and the fallback.
- `frontend/doc/architecture/things-that-bit-us.md` — four entries, the
  load-bearing one being that `notes.updated_at` is not a content version.

# Follow-up

Nothing is left unmet. What this unblocks:

- **`F052` (sections).** Pinned and other notes become two grid slivers in
  one `CustomScrollView`, each with its own `MasonryLayout`. The delegate
  takes a layout, so a second one costs nothing.
- **`F023` (selection border).** A border on a card changes its height only
  if it is drawn inside the card's box; `NoteCardGeometry` is where it would
  be declared.
- **`F026` (drag to reorder).** `MasonryLayout` already holds every card's
  rect, so "which index is under this point" is a method on the value object
  rather than a reach into the render tree — the reason this shape was
  chosen over a render sliver.

Two things this deliberately did not do, both as scoped: the trash keeps its
fixed-extent grid, and the column count stays a 1↔2 toggle rather than a
width-derived number. The count is an input to the layout, so deriving it is
one line here.
