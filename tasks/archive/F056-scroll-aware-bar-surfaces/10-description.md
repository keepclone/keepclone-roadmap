# Say what the editor's scrolling hides, at every edge

# Abstract

Both bars paint a surface whether or not the note runs under them, and
nothing says the formatting row continues past the close button

# What this task grew to cover

It was written about the two bars alone. The rest arrived on 2026-08-15,
when the user reviewed `F048` on a device and reported four things in one
message — the bottom bar's missing surface among them. `F048` was accepted
and closed as it stood, so the other three landed here rather than reopening
it: they are the same subject read at a different edge, and the user asked
for one task rather than two.

Everything below the "The formatting row's own edges" heading is that
addition. The bars' half was settled before any code existed and has not
been edited since.

# Context

The editor is one scrolling column with a bar at each end
(`frontend/doc/architecture/editor-screen.md`). When the note is scrolled to
the top there is nothing of it behind the app bar; when it is scrolled to the
bottom there is nothing of it behind the strip. A bar that paints a surface
in those states draws a band that separates nothing from nothing — which is
what makes the editor look like three stacked panels rather than one note.

The two bars should behave as one rule seen from both ends: **a bar paints a
surface exactly while the note runs under it, and none at the edge it is
joined to.**

Material 3 already says half of this. A top app bar is `surface` at rest and
`surfaceContainer` once content scrolls under it, and Flutter's `AppBar`
implements it as the `scrolledUnder` widget state. Nothing says it for the
bottom, and `BottomAppBar` has no equivalent — but the note between them is a
single scroll view, so the missing half is the same rule read from its other
edge.

**`F048` leaves the strip painting nothing at all.** That is the correct
resting state and the wrong middle state, and it is deliberately where `F048`
stops: this behaviour needs the note's scroll position, which the controls'
chrome does not. `F048` leaves the strip's background as some widget's
business rather than `BottomAppBar`'s, so this task is an addition to it and
not an undo of it.

**Nothing visible changes at rest, today.** The app bar's resting colour and
the `Scaffold`'s background are both `surface`, so "no surface" and "surface"
look identical until a bar paints its scrolled-under colour. The rest state
starts to matter for its own sake once notes carry their own colour
(`F014`) and the note's background is what should run behind both bars.

## What is already known about the signal

Recorded here because it was worked out while splitting this task off, and
because it is the whole of the risk.

- The body is one `AppFlowyEditor`. `PageBlockComponent` renders the header
  (attention strip and title) as item 0 and the footer (label chips) as the
  last item of the same list, so both bars really do sit against the two
  edges of one scroll view.
- That list is a `ScrollablePositionedList` vendored inside
  `appflowy_editor`, and its viewport is an `UnboundedRenderViewport`:
  min and max scroll extent are recomputed each layout around a centre sliver
  that moves when the list is scrolled to an index, and a `SliverList`
  reports an *estimated* total extent. So `extentBefore` and `extentAfter`
  off a `ScrollNotification` may not mean here what they mean in an ordinary
  `ListView`. They are plausible — the estimate is exact at the edges, which
  is the only place this task reads them — but they must be checked on the
  real editor before anything is built on them.
- If they cannot be trusted, the same package offers a signal that does not
  depend on them: `EditorScrollController.itemPositionsListener` publishes
  the visible items with `itemLeadingEdge` and `itemTrailingEdge` as
  fractions of the viewport, so "at the top" is item 0 with a leading edge of
  0 or more, and "at the bottom" is the last item with a trailing edge of 1
  or less. Taking that route means the screen creates and owns an
  `EditorScrollController` and passes it to `AppFlowyEditor`, which then
  leaves disposing it to the screen.
- Whichever signal is used, **it has to update when the metrics change
  without a scroll** — the keyboard opening, or the note growing a line while
  the user types. A `ScrollUpdateNotification` does not fire for those, which
  is also why `AppBar`'s own `scrolledUnder` is not enough on its own: it
  would go stale exactly while the user is typing, which is when the strip
  matters most.
- **One source of truth for both bars.** Not Flutter's built-in state for the
  top and something of ours for the bottom: two mechanisms with different
  update rules will disagree, and the disagreement will be visible as one bar
  reacting and the other not.

## Not in scope

Other screens keep Flutter's default app-bar behaviour. The notes list, the
labels screen and settings all have an app bar over a scrollable and could
adopt the same rule, but nothing has been said about how they should look and
this task is not the place to decide it. Build the mechanism so that adopting
it elsewhere is wiring rather than a rewrite, and leave the wiring undone.

## The formatting row's own edges

Added on 2026-08-15, from the same review.

Eight controls do not fit a phone, so the formatting row scrolls
horizontally with the close button pinned outside it — a control the user
has to scroll to in order to get back out is a trap
(`frontend/doc/architecture/editor-screen.md`). Once `F048` took the
`BottomAppBar` away, that pinned button sits on nothing: the row simply
stops at its left edge, and clear formatting — the control most often
hidden — gives no sign that it is there at all. On a 360dp screen that is
exactly one control out of reach with nothing to suggest it exists.

The row also runs its six style controls together with no grouping, though
it answers two different questions: what this *paragraph* is (H1, H2, Aa)
and what this *run of characters* is (bold, italic, underline).

And the note itself scrolls with no scrollbar, so a long note cannot be told
from a short one without dragging it.

# Goal

Each of the editor's two bars paints a surface exactly while the note runs
under it, and none at the edge it is joined to; and each of its two scroll
views says what it is hiding.

# Acceptance Criteria

- With the note scrolled fully to the top, the app bar paints no surface: the
  editor's background runs behind it, with no divider, elevation, shadow or
  surface tint.
- The moment any part of the note is scrolled under the app bar, it paints a
  surface; returning to the top takes it away again.
- With the note scrolled fully to the bottom, the bottom strip paints no
  surface, on the same terms.
- The moment any part of the note is below the strip, it paints a surface;
  returning to the bottom takes it away again.
- A note short enough not to scroll leaves both bars bare.
- The state is right after a change that is not a scroll: the keyboard
  opening or closing, and typing enough to make a short note scrollable.
- Both rows of the strip behave identically — the action row and the
  formatting row share the strip, and the surface belongs to the strip rather
  than to either row.
- The surface is one colour role for both bars, taken from the scheme and
  decided in `app_theme.dart`; no hardcoded `Color`.
- The change is animated rather than snapping, on the same terms Material
  gives a top app bar.
- `B014` still holds: the strip stays above the keyboard and clear of the
  gesture inset, and its tests still pass.
- Both brightnesses checked, since the app follows `ThemeMode.system`.

## For the formatting row's edges

- A vertical hairline sits between `Aa` and bold, marking where the row's
  question changes from paragraph to characters.
- The hairline carries no horizontal padding or margin of its own, so the
  buttons either side keep the spacing every other pair has.
- **While any control is still hidden under the close button**, the row
  marks its own right edge with a small shadow over what is hidden. That
  mark is taller than the hairline, so the two are not read as saying the
  same thing.
- **The mark is gone once the row is scrolled fully right**, and with it
  gone the gap between the last control and the close button is the same gap
  every other pair has. A row wide enough for all eight controls never shows
  it at all.
- The mark is legible in **both** brightnesses — a shadow that is black over
  a dark bar is not a mark at all.
- The formatting row shows a horizontal scrollbar while it is being
  scrolled, and not otherwise.
- The note shows a vertical scrollbar while it is being scrolled, and not
  otherwise.
- The close button wears **no fill of its own**. Whatever the strip is
  painting shows through it, the way it does through an off style toggle.
- No control changes what it does, and every existing `tooltip` survives.

## What the two bars have to agree on

- The app bar and the bottom strip paint the **same colour on screen**, not
  merely the same colour role. Elevation, tint and shadow are part of what a
  bar paints, and a role alone does not settle them.

# Decision

## Three container roles, in a ladder

Settled with the user on 2026-08-15 over three passes. The first reading put
the filled-label colour on the close button and was corrected within the
round; the third pass replaced the whole ladder against a proper rendering.

| Layer | Role |
| --- | --- |
| the note | `surface` |
| a bar over it, while the note runs under it | `surfaceContainerHigh` |
| a pressable control on that bar (`F048`) | `surfaceContainerHighest` |

**The bar's role is the one thing here not taken at face value.** A bar over
content is the layer a *filled* chip sits on, and `surfaceContainerLow` is
what a filled chip resolves (`material/action_chip.dart`,
`_ActionChipDefaultsM3.color`, elevated variant) — which is where the user
pointed. On this app's amber seed that role lands at `(252,242,229)` against
a `surface` of `(255,248,242)`: a three-value step, invisible on a phone.
But we should spends about ten times that (`(252,252,254)` → `(226,226,238)`).
`surfaceContainerHigh` is the largest step available that still leaves an
enabled control's fill a step above the bar, so the ladder stays in order.

**There is no fourth layer.** The close button has no surface of its own —
see below — which also removes the collision the earlier ladder carried,
where a disabled control and a painted strip resolved to the same colour.

**A disabled control now paints no fill at all** rather than a near-surface
one (`F048` said "loses its chrome", and this is that, exactly). A fixed
near-surface fill cannot be right: the strip under these controls paints two
different surfaces depending on where the note is scrolled, and a fill
lighter than a painted strip would leave the disabled control the brightest
thing in the row.

## The edge is the affordance; there is no surface

The close button is pinned, and wears nothing the other controls do not. In
a row where a fill means a style is on, a permanent fill on the one control
that never scrolls away reads as a style stuck on — and it is not needed:
what says "the row continues under here" is a small gradient drawn over the
row's own last pixels, full height, and only while it is true. Keep does it
the same way, and gives the pinned button no fill either.

An edge that marks nothing claims there is more to see, so with the row at
its end the close button must read as simply the last control in it. That
also settles the spacing: neither the hairline nor the edge may take
horizontal space, or the row would jump as the edge came and went.

**Light casts a shadow and dark cannot.** Black over a dark bar is nothing,
so the edge darkens in light and lifts in dark — which is how Material
states elevation in dark to begin with.

## Both scrollbars fade rather than staying

Asked for explicitly. Flutter's plain `Scrollbar` already behaves this way,
so neither gets `thumbVisibility`.

# Evidence

- User report, 2026-08-15: "the background of the appbar and background of
  the bottombar behave similar: when scrolled completely to top (resp.
  bottom) the background should not render a surface but the moment it is not
  directly connected to the current scroll window (not at top or at bottom)
  it should render the surface"
- `frontend/doc/architecture/editor-screen.md`, "The note is one scrolling
  column, header to footer" — why both bars sit against edges of one scroll
  view
- `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart:165`
  — the `AppBar`, which today carries no theme and so takes Flutter's
  defaults; `:232` — the strip in the `bottomNavigationBar` slot
- `appflowy_editor` 6.2.0,
  `lib/src/flutter/scrollable_positioned_list/src/viewport.dart` — the
  unbounded viewport, and
  `lib/src/editor/editor_component/service/scroll/editor_scroll_controller.dart`
  — `itemPositionsListener`, the alternative signal
- `F048` — the task this was split out of, on 2026-08-15, and the one that
  took the `BottomAppBar` away and left the pinned close button on nothing
- User report, 2026-08-15, reviewing `F048` on a device: "vertical divider
  between Aa and B"; "between clear formatting and X it should rather show a
  small left-shadow (should be: the x is on a surface under which the rest
  scrolls under; this should be a tiny bit higher than the divider within
  the formatting buttons), but it should NOT render when uses scrolled fully
  to the right"; "scroll show a horizontal scroll bar at the bottom"; "show
  a vertical scroll bar while scrolling the note editor"
- User correction, same day: "not the close buttons surface should have a
  color as the filled label but the appbar and bottombar (when vertically
  scrolled)"; "the horizontal scrollbar should also only be visible while
  scrolling the formatting buttons"
- `frontend/lib/notes/presentation/note_editor/widgets/markup_toolbar.dart`
  — the row, and the close button pinned beside it
- User report, 2026-08-15, third pass: both bars at both ends of a note in
  both brightnesses, and the formatting row partly and fully scrolled.
  Every colour claim in the Decision above is from this report rather
  than eyeballed; the pixel values are in `40-log.md`.
