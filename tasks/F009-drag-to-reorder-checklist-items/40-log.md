# Log

## Baseline

Before the first edit, on `feat/F009-drag-to-reorder-checklist-items` cut
from `main` at `8818ee6`:

```
cd frontend && fvm flutter analyze   ->  No issues found!
cd frontend && fvm flutter test      ->  All tests passed!  (1486)
```

Nothing in the tree to explain away, and nothing the branch inherits.

## What the plan did not know

**The five builders became five one-line subclasses, not a decorator.** The
plan says `_boxed` "wraps the builder's widget in `ReorderingLine`", and the
obvious way — one decorating `BlockComponentBuilder` around each packaged one
— changes what the map's values *are*: `configuration`, `showActions` and
`validate` would have to be forwarded, and `builders[type] as
ParagraphBlockComponentBuilder` stops holding. A mixin over five thin
subclasses keeps every field where it always was and changes only what they
build. The `build` override has to return a `BlockComponentWidget`, so
`ReorderingLine` mixes that in and delegates its five getters to the block it
wraps.

**A drag can outlive the line it is carrying.** Not in the plan's risks, and
real: the note is a `ScrollablePositionedList.builder`
(`page_block_component.dart:94`), the dragged line's slot stays at the
position it started in, and a drag held at an edge auto-scrolls away from that
slot until the list stops building it. The `ReorderingLine` element goes, the
handle's recognizer is disposed with it — and `MultiDragPointerState.dispose`
does **not** cancel its client — so the drag would have hung with a preview
nothing could clear. `LineReorderController.releaseLift` ends it from the
line's own `dispose`, deferred one frame because the tree is locked during
`finalizeTree` and settling the other lines back would be a `setState` the
framework refuses. A second finger on a second handle is declined for a
related reason: the first drag's geometry describes a note without a preview
on it.

**The target is counted against the note as it stood, not against the
preview.** Both spaces are defensible and only one is symmetric. Counting the
siblings whose centres the dragged line has passed *in the removed-space
layout* makes the first downward step cost nothing at all while the first
upward step costs a whole line; counting them in the original layout makes
both cost half of each line involved. `LineReorderDrag.targetAt` does the
latter, and `line_reorder_drag_test.dart` pins the symmetry.

**An unbuilt sibling is counted by its index, not stacked.** The plan places a
sibling that scrolls into view mid-drag by stacking its height onto a known
neighbour, which is what `_centresFrom` does. What it does not say is what to
do with one that is *still* unbuilt: it has no centre to compare against, but
it is unambiguously above or below the dragged line, and `targetAt` counts it
by which side its index falls on. Without that, every slot past the first
unmeasured sibling would have been off by one.

## Corrected in review

**A drag ran in both axes and had to run in one.** The lifted line followed
the finger sideways as well as up and down, which reads as a gesture that is
about to do something — and nothing horizontal has an answer here, because a
line moves among its siblings and its depth never changes. It is now drawn at
the horizontal position it started in. `F010` is what gives the other axis a
meaning: the same handle will indent, and the first movement is what decides
which of the two a drag is and locks it there. Only `topLeftAt` changes when
it does — nothing that resolves a target reads the horizontal at all, so the
lock has one place to live.

**The lifted line was drawn over the chrome, and the dim went round its own
background.** Two more corrections from the same review, and the first has one
cause: `OverlayPortal` targets the nearest overlay above it, and with none in
the note that is the `Navigator`'s, which covers the whole `Scaffold` — so a
carried line slid across the app bar and the bottom strip. An `Overlay.wrap`
around the editor scopes it to the body, which a `Scaffold` paints before
either bar. It is safe to nest one there because every overlay
`appflowy_editor` puts up asks for the root by name (`rootOverlay: true`), and
`HashtagLabelPicker` is deliberately left outside the wrap: its card is placed
in screen coordinates and belongs over the chrome.

The second was mine and was already wrong before the review asked for the
shadow: the lifted line was `Opacity(child: ColoredBox(...))`, so a *ticked*
line being carried was 65% transparent surface and all, and the lines it
passed showed through it. The dim belongs inside the background, which is also
where it is in the note — over the words and the box, never over the surface
they sit on.

**Scoping the overlay displaced the line it was carrying, and the test
harness could not see it.** A `Positioned` inside an `overlayChildBuilder` is
measured from the overlay's own top-left; the route's overlay starts at the
screen's, so handing it a global offset had been exactly right by accident.
Putting the line into the note's own overlay put an app bar above it and the
note's inset beside it, and the row jumped out from under the finger by the
distance between the two origins.

The harness was the real defect: it pumped the editor at the screen's origin,
where the two frames coincide, so every "follows the finger" assertion stayed
green through a bug the user could see immediately. It now gives the note a
bar above it and an inset beside it, which reproduces the displacement — and
the conversion, at the point the line is placed, clears it.

**The shadow was too heavy at first.** Corrected against the figure this
repository already had for the same statement: `scrolledUnderEdge` spends a
few device pixels and about a tenth of the surface's value, and says in its
own comment why more reads as a border rather than a lift.

**The carried row was drawn in the note's text column, not across it.** Keep
lifts a full-width row; this lifted the block, which is the width the words
are set in. Two things had to move for it: the overlay out of the note's 16px
inset — and `HashtagLabelPicker` above both, since it has to stay *outside*
that overlay and was underneath the inset — and the placement, which now draws
a surface across the whole overlay and puts the line on it at the inset it
already had. The line keeps the width it was measured at rather than being
stretched to the surface; stretched, a long row re-wraps to a different number
of visual lines the instant it is grabbed, which is the risk the plan named.

Hoisting the picker costs nothing: it is a pass-through `OverlayPortal` whose
card is placed in screen coordinates, so where it sits in the tree does not
bear on where the card lands — only on which overlay it targets, and above the
wrap it goes on targeting the route's, which is what puts it over the chrome.
