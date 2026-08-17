# Plan — F056

Written after execution; `20-prompt.md` says why. This is the shape the
change actually took, not a shape that was chosen in advance.

## Analysis

Four edges, two scroll views, one question: what is hidden, and does
anything say so.

### The two bars

They are one rule read from opposite ends of one scroll view, and Material
gives away exactly half of it.

**The top half is a colour swap.** `AppBar` already resolves
`WidgetState.scrolledUnder` for itself and already changes colour on it — it
just changes to Material's own `surfaceContainer`. `_AppBarDefaultsM3` is
reached only *after* `widget.backgroundColor` has been resolved against the
same state set (`material/app_bar.dart`, `_resolveColor`), so handing it a
`WidgetStateColor` replaces the colour without touching the machinery that
decides when it applies.

**The bottom half has no equivalent** and is written by hand.

**The signal, which is the whole of the risk `10-description.md` names.**
The body's scroll view is a `ScrollablePositionedList` vendored inside
`appflowy_editor`, and it keeps its `ScrollController` private — nothing can
attach to it, so the metrics come off the notifications. Two are needed:
`ScrollNotification` for scrolls, and `ScrollMetricsNotification` for
everything that moves the end of the note without one, which is the keyboard
opening and the note growing a line under the caret. Both are filtered to
`depth == 0`, so a scrollable nested inside the note cannot answer for it.

`extentAfter` was the open question the description left. It is trustworthy
here: the viewport is unbounded and the list's total extent is an estimate,
but the estimate is exact at the ends and the ends are the only place this
is read. Confirmed on a device rather than argued — `40-log.md`.

### The formatting row

The same missing controller bites twice. The note's vertical scrollbar has
nothing to attach to either, so it rides in the same widget that reports the
metrics — one place, one plumbing, and no way for the two to disagree.

The row itself is the opposite case: it *can* own a `ScrollController`, and
has to, because two things outside the scroll view read it — the scrollbar
over it, and the edge at its right end, which needs `extentAfter` to know
whether anything is still hidden. A listener alone is not enough: the answer
also changes when the strip's width changes without a scroll, so there is a
post-frame read as well. That is what makes a row wide enough for all eight
controls start unmarked rather than acquire a mark on the first scroll.

The mark belongs to the row and not to the close button, which wears no fill
of its own. It is a `Positioned` overlay inside the `Expanded`, so it takes
no width and the spacing at the end of the scroll is the spacing every other
pair of controls has.

## Implementation Strategy

1. `app_theme.dart` — `barSurface` (`surfaceContainerHigh`),
   `editorAppBarBackground` (a `WidgetStateColor` over it),
   `scrolledUnderEdge` with its width, and `controlGroupDivider`; and a
   disabled action's fill goes to transparent, since `barSurface` moving up
   would otherwise leave a disabled control brighter than the strip it sits
   on.
2. `note_editor_screen.dart` — `_NoteScroll` wraps the body, reports the
   metrics and carries the note's vertical scrollbar; `_noteRunsUnderStrip`
   on the state; `_StripSurface` wraps the strip *outside* its `SafeArea`,
   so the colour reaches the screen edge, and animates over
   `kThemeChangeDuration`. The app bar takes `scrolledUnderElevation: 0`, or
   the same role paints two colours.
3. `markup_toolbar.dart` — the row becomes stateful and owns its
   `ScrollController`; `_GroupDivider` between the block styles and the
   character styles; `_ScrolledUnderEdge` as a `Positioned` overlay on the
   row's right end, so it takes no width; a plain `Scrollbar` over the row.
   The close button is an ordinary control with no fill of its own.

## Files to Modify

| File | Region |
| --- | --- |
| `frontend/lib/core/theme/app_theme.dart` | four surface/edge roles, and a disabled action's fill |
| `.../note_editor/note_editor_screen.dart` | the app bar's background and elevation, the body's wrapper, the strip's wrapper, one field and one method |
| `.../note_editor/widgets/markup_toolbar.dart` | `MarkupToolbar` becomes stateful; `_GroupDivider` and `_ScrolledUnderEdge` are new |
| `frontend/doc/architecture/editor-screen.md` | two new sections |
| `frontend/test/notes/note_editor_screen_test.dart` | five cases |
| `frontend/test/notes/markup_toolbar_test.dart` | six cases |
| `frontend/test/notes/editor_bottom_bar_test.dart` | the disabled fill |
| `frontend/test/core/control_chrome_contrast_test.dart` | both strip surfaces, and the ladder |

## Task Checklist

1. The roles in `app_theme.dart`.
2. `_NoteScroll` and `_StripSurface`, and the field between them.
3. The row's controller, `_GroupDivider`, `_ScrolledUnderEdge`, the
   scrollbar.
4. Widget tests for both halves.
5. `fvm flutter test && fvm flutter analyze && fvm dart format .`
6. Look at it on a device: both ends of the note, both ends of the row,
   both brightnesses.
7. `frontend/doc/architecture/editor-screen.md`.

## Risks

- **`extentAfter` on an unbounded viewport.** The named risk. Checked on a
  device at both ends in both brightnesses.
- **The two bars disagreeing.** One colour role and one scroll view is not
  enough, and this one landed: `AppBar` raises itself to elevation 3 under a
  scroll and `Material` blends its surface tint in there, so the two painted
  visibly different colours off the same role. `scrolledUnderElevation: 0`
  settles it. The *timing* of the top is still Material's own, which is the
  one place they could still drift; nothing has been seen.
- **The bar's colour being a step nobody can see.** The token that names
  the layer, `surfaceContainerLow`, is exactly that on this seed.
- **The edge reading as a permanent border, or as a stripe.** It is the
  affordance, not a surface, so it has to go when it stops being true, and
  it has to be faint enough to read as a shadow. Both are things only a
  device could settle; the values are in `40-log.md`.
- **A shadow that does not exist in dark.** `BoxShadow` is black, and black
  over a dark bar is nothing. The edge is a gradient that darkens in light
  and lifts in dark instead.
