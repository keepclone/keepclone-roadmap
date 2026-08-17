# Plan — F054

# Analysis

Flutter cannot vary tile height through any delegate it ships, but it does
not forbid one: `SliverGridLayout.getGeometryForChildIndex` returns a full
`SliverGridGeometry` per index, and the framework documents that tiles may
be placed arbitrarily. What has been missing is not the seam but the
heights, and `F053` supplies them by putting a card's content in the query
rather than in a `FutureBuilder`.

Three facts were checked against Flutter 3.32.0 rather than assumed:

- **`RenderSliverGrid.performLayout` takes `leadingScrollOffset` from the
  first built index** and `math.max`es `trailingScrollOffset` across the
  children it lays out. A packing whose offsets could decrease with the
  index would break the first half of that.
- **Shortest-column packing cannot decrease.** A card's offset is the
  minimum of the column heights before it; placing a card only ever
  increases one column, so the minimum is non-decreasing. The property
  holds by construction, and the VM test asserts it anyway.
- **The grid builds a contiguous index range**, so `minIndexAt` may be
  conservative but must never be too high. With varying extents the first
  visible card is not the first card whose offset passes the target — a
  taller earlier card can still overlap — so the answer is the smallest
  index whose *trailing* edge is past the offset.

The card's own two text rules land here rather than in `F050` for the same
reason the layout does: an unbounded title and a ten-line body are exactly
the two things a fixed tile cannot show. They are one line of `Text`
configuration each and they are what makes the height genuinely variable,
so they belong in the task that can render the result.

The risk that decides the design is not the sliver: it is that the card's
height ends up described twice, once by `NoteCard` and once by
`NoteCardMetrics`, and the two drift. The counter is structural — the
metric mirrors the card's rows and shares its constants — plus one test
that compares the prediction against the laid-out widget across a matrix.
That test is the acceptance criterion the rest of the approach rests on.

# Implementation Strategy

Model, metric, adapter, screen — in that order, because each is testable
before the next exists and the two durable pieces are the two that need no
Flutter widget to test.

`MasonryLayout` is written first and completely, against VM tests, with no
widget in sight. `NoteCardMetrics` follows and is proved against the real
card. Only then does the delegate appear, at which point the interesting
questions are already answered and what remains is forwarding four methods.

`_NotesBody` becomes stateful for one reason: the layout must not be
recomputed in `build`. The list already rebuilds on every sync-status
publish, and measuring the account each time is precisely the cost this
milestone has been removing.

# Files to Modify

| File | Change |
| --- | --- |
| `notes_list/layout/masonry_layout.dart` | new; packing, rects, extent, index range |
| `notes_list/layout/note_card_metrics.dart` | new; one card's height, memoized |
| `notes_list/layout/masonry_grid_delegate.dart` | new; the `SliverGridLayout` adapter |
| `notes_list/notes_list_screen.dart` | `_NotesBody` stateful; delegate in, `mainAxisExtent` out |
| `notes_list/widgets/note_card.dart` | title unbounded, body at ten lines; constants the metric shares |
| `test/notes/masonry_layout_test.dart` | new; VM |
| `test/notes/note_card_metrics_test.dart` | new; `flutter_test`, the prediction matrix |
| `test/notes/notes_list_screen_test.dart` | height difference, laziness, text scale |
| `doc/adr/0031-...md`, `doc/adr/README.md` | the decision and its index row |
| `frontend/doc/architecture/notes-list.md`, `architecture.md` | the page and its link |

# Task Checklist

1. `MasonryLayout` with its VM tests, including the monotonicity property
   and the overlapping-tall-card case.
2. The card's title and body rules — unbounded wrap, ten lines — with the
   widget tests that pin them.
3. `NoteCardMetrics` with the prediction matrix against the real card at
   two text scales.
4. The delegate; forward the four methods; `shouldRelayout` on the layout.
5. `_NotesBody` stateful, recomputing on items, column count, width and
   text scale; delete `mainAxisExtent`.
6. Widget tests: shorter card, bounded build count, reflow on scale.
7. Format, analyze clean, whole suite green.
8. ADR-0031 and its index row; `architecture/notes-list.md` and its link.
9. `50-result.md`, naming what `F052` and `F026` can now assume.

# Risks

- **The prediction drifts from the card.** The failure is invisible in
  review and looks like overlapping or gapped cards at runtime. Mitigated
  by sharing constants and by the matrix test; if a case cannot be made
  exact, log it before loosening the assertion, because a tolerance hides
  the next drift too.
- **`TextPainter` needs the engine**, so `note_card_metrics_test.dart` is a
  `flutter_test` file and `masonry_layout_test.dart` is a VM one. Putting
  the model's tests in the widget file would cost the fast feedback that
  makes the model worth extracting.
- **Measuring in `build`** would reintroduce the cost `F053` removed, five
  seconds at a time, through the sync-status rebuild. The stateful
  recompute is not a refinement; it is the point.
- **`minIndexAt` off by one is silent** — it shows as a card missing at the
  top of the viewport only at some scroll offsets. The generated-heights
  test is what catches it.
- **The adapter may not behave.** The fallback is the same model over a
  `Stack`, not a package and not a render object. It loses laziness, so it
  is a last resort and a follow-up, never a quiet substitution.
- **This is the largest task in v1** and three tasks queue behind it.
  If the model is right and only the adapter is wrong, `F052` and `F026`
  are still unblocked — which is why the model is built and tested first.
