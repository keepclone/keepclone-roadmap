# Lay the notes list out as a masonry it computes itself

# Abstract

Every card is 220 pixels tall whatever it holds

# Context

The notes list is a `GridView.builder` with
`SliverGridDelegateWithFixedCrossAxisCount(mainAxisExtent: ...)`
(`notes_list_screen.dart:228-233`), so every tile is exactly as tall as
that one number. A one-line note gets the same box as a ten-line one.
Keep's list is a masonry: a card is as tall as what is in it, and short
notes sit beside long ones.

This was the first acceptance criterion of `F050` and had no known
implementation, which is what put that task back in the backlog on
2026-08-15. It is split out here so `F050` could ship the card while the
layout was argued.

**Two of the card's own rules came with it**, and for the same reason: the
title must wrap without ever fading out, however long it is, and the body
must show up to ten wrapped lines. Neither is renderable inside a tile of
fixed height, so both land here rather than in `F050` — and both are what
make the height genuinely variable, which is the point of the layout.

**It is also the foundation three later tasks stand on.** `F052` puts two
sections on it, `F023` puts a selection border on its cards, and `F026`
drags a card to a new position in it — and a drag needs to know where every
card *is*, which is exactly what a layout that computes itself knows and a
layout that discovers itself does not. Choosing this was choosing for all
four.

# Goal

The list lays itself out as a masonry from heights it computes before any
card is built — lazily, without a dependency, with an exact scroll extent,
and with the geometry available as a value that later tasks can ask
questions of — and the card's text is finally allowed to be as long as it
is.

# Acceptance Criteria

- A card's height follows its content: a note with a one-line preview and
  no labels is visibly shorter than one with three lines and three labels.
- **The title is not bounded and never fades out.** It wraps for as many
  lines as it needs, preferring word boundaries and breaking a word only
  when one word is wider than the column. A very long title makes a very
  tall card, which is what Keep does.
- **The body shows at most ten wrapped lines**, under the same wrapping
  rule, and the last line that fits ellipses when there is more. Ten lines
  after wrapping — not a character count, which is what
  `documentPlainTextPreview`'s bound is for and why it is no longer the
  visible limit.
- Cards pack into the shortest column, so the columns stay level — not
  round-robin, which leaves them visibly unequal.
- **The list stays lazy.** With several hundred notes, the number of cards
  built is bounded by the viewport and its cache extent, not by the account
  size.
- The scroll extent is exact rather than estimated: the scrollbar is
  honest at every offset, including a jump to the end.
- **The predicted height equals the laid-out height**, asserted over a
  matrix of cards — empty, one line, three lines, no labels, three labels,
  the `and N more` case, with and without the attention marker. This is the
  test the whole approach rests on; without it the two descriptions of the
  card drift and the symptom is overlapping cards.
- Raising the system font scale reflows the list rather than clipping it,
  and the prediction still matches.
- The column-count toggle keeps working, and the layout takes the count as
  an input so a width-derived count is a later change and not a rewrite.
- The geometry is a value object with its own unit tests, independent of
  Flutter's widget layer: given heights, a column count and spacings, it
  answers where each card sits, how tall the whole thing is, and which
  indices a scroll offset can see.
- `mainAxisExtent` is gone from `notes_list_screen.dart`.
- No new dependency.
- The decision is recorded as an ADR and described in
  `frontend/doc/architecture/`, because the next person to meet this
  problem will otherwise propose a package again.

# Evidence

- User instruction, 2026-08-15, choosing the geometry-first layout over a
  dependency, a render-object masonry and keeping a fixed extent
- `frontend/lib/notes/presentation/notes_list/notes_list_screen.dart:228-233`
  — the fixed extent
- `api.flutter.dev`, `SliverGridLayout`: "The tiles can be placed
  arbitrarily, but it is more efficient to place tiles roughly in order by
  scroll offset because grids reify a contiguous sequence of children."
- `packages/flutter/lib/src/rendering/sliver_grid.dart` at 3.32.0 —
  `RenderSliverGrid.performLayout` takes `leadingScrollOffset` from the
  first built index and `math.max`es the trailing edge across children
- `doc/roadmap/tasks/F053-what-a-card-renders/` — the projection that makes
  a card's content known before it is built

# The shape

Four pieces, in dependency order. The first two are the durable ones.

| Piece | What it is | Where it is tested |
|---|---|---|
| `NoteCardMetrics` | how tall a `NoteListItem`'s card is, at a given width and text scale — the title unbounded, the body capped at ten lines | `flutter_test`, because `TextPainter` needs the engine |
| `MasonryLayout` | given heights, a column count and spacings: rects, total extent, and the index range a scroll offset can see | plain VM test, no widgets |
| the grid delegate | a `SliverGridDelegate` whose `SliverGridLayout` reads `MasonryLayout` | widget test |
| `_NotesBody` | recomputes the layout when the items, the width or the text scale change — never in `build` | widget test |

**The durable asset is the model; the sliver is an adapter.** If the
adapter misbehaves against `RenderSliverGrid`, the same `MasonryLayout`
drives a `Stack` of `Positioned` children inside a scroll view — the
non-lazy fallback, correct rather than approximate because the geometry is
already exact. That asymmetry is the reason this approach was chosen over
writing a render object.

## Why a delegate can do this, when it could not before

`F050`'s earlier text said a custom `SliverGridDelegate` was not an option
because "a delegate computes geometry from the index alone, before any
child is laid out, so it cannot know how tall a card wants to be". The
second half was a statement about the card, not about Flutter:
`SliverGridLayout.getGeometryForChildIndex` returns a full
`SliverGridGeometry`, `mainAxisExtent` included, and the framework's own
documentation says tiles may be placed arbitrarily. `F053` removes the
reason the card's height was unknowable, and the objection goes with it.

Two properties make the adapter well-behaved rather than merely allowed:

- **Shortest-column packing is monotonic in scroll offset.** A card's
  offset is the minimum of the column heights before it, and no column
  height ever shrinks, so `offset(k+1) >= offset(k)`. `RenderSliverGrid`
  takes its leading scroll offset from the first built index alone, which
  is only correct under exactly that property.
- **The index range is exact, not estimated.** `computeMaxScrollOffset`
  returns the packed height, and the min/max index for an offset come from
  the same precomputed table. The one subtlety: because extents vary, the
  first *visible* index is not the first index whose offset passes the
  target — an earlier, taller card can still overlap it — so the minimum
  index is the smallest index whose trailing edge is past the offset.

# The options, and why this one

Recorded so the argument is not had again.

## A — `flutter_staggered_grid_view` — refused

`MasonryGridView.count` and `SliverMasonryGrid`: a lazy masonry, pure
Dart, MIT, no transitive dependencies. It was the original recommendation.

**Refused by the user on 2026-08-15: it is not maintained** — 0.7.0, last
published about three years ago, pre-1.0. Decisive for a package in the
render path of the app's main screen, where a future Flutter release
breaking it breaks the notes list, and where the mitigation on offer
(vendor it) is the same unmaintained code with our name on it.

## B — a hand-rolled non-lazy masonry

A `SingleChildScrollView` over a `Row` of `Column`s. About thirty lines,
no dependency — and it loses lazy building, which `frontend/CLAUDE.md`
names as a rule. Round-robin distribution also leaves the columns visibly
unequal, and the fix needs heights, which is this task's own answer
arrived at the long way.

## C — keep a fixed extent

Deliver nothing of the height, only the card fixes. That is what `F050`
now is, and it is why this task exists separately.

## D — a masonry render sliver of our own

A `RenderSliverMultiBoxAdaptor` subclass that measures children as it
builds them and packs them into the shortest column — what the refused
package is. It needs no predicted heights, and it pays for that with
estimated scroll extents, expensive backward scrolling, and the least
familiar code in this repository. `F026` would then have to reach into
render objects to find out where cards are.

## E — the geometry-first layout — **chosen, 2026-08-15**

Predict the heights, pack them in plain Dart, and hand the result to a
stock `SliverGrid` through a small custom `SliverGridLayout`. Lazy, no
dependency, exact extents, unit-testable without a widget, and the same
value object `F026` needs to work out where a dragged card should land.

Its price is that the card's height is described twice — once by the
widget, once by the metric. That is a real hazard and it is why the
prediction test is an acceptance criterion rather than a nicety.

## What the library search found

Run on 2026-08-15, across pub.dev, for the whole requirement — masonry
*and* reordering, on Android, iOS, web and desktop, actively maintained.

| Package | Masonry | Reorder | Lazy | State |
|---|---|---|---|---|
| `flutter_staggered_grid_view` | yes | no | yes | 0.7.0, ~3 y — refused |
| `waterfall_flow` | yes | no | yes | fluttercandies, MIT, 3.1.1 ~18 mo, last commit Jan 2025 |
| `flutter_reorderable_grid_view` | **no**, equal tiles only | yes | with a builder | maintained, 5.7.0, 2 mo |
| `reorderable_grid` | no | yes | yes | 1.0.13, 6 mo |
| `reorderable_staggered_scroll_view` | yes | yes | no | 0.0.2, 2 y, built on the refused package |
| `flutter_staggered_grid` | yes | no | yes | 0.1.2, 2 mo, 2 likes, unattributed republish |

**No maintained package does both.** The two capabilities are disjoint
across the ecosystem, and every package that unions them is built on the
one that was refused. A masonry package would therefore have bought v1 a
shortcut and charged `F026` a rewrite.

# What this is not

- **Not the trash.** `trash_screen.dart` keeps its fixed-extent grid and
  its own card. The model is reusable there later; doing it here would
  widen a task that is already the largest in the milestone.
- **Not the sections.** `F052` puts `Pinned` and `Others` on top of this,
  as two grid slivers in one `CustomScrollView`.
- **Not the drag.** `F026` adds "which index is under this point" and the
  animation between two layouts. This task leaves the model able to answer
  that and does not answer it.
- **Not a responsive column count.** The toggle stays 1↔2; the count is an
  input, so deriving it from the width later changes one line.
