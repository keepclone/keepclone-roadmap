# Result — F056

## Commit

Sits on `F048`'s branch, `style/F048-editor-control-chrome`, because it was
built there in the same round — the strip's surface cannot be separated from
the strip that had just stopped painting one, and the row's edges are in the
same file `F048` had just rewritten. `F048` is already `done`, so this is
the only task the branch still answers to.

```text
feat(editor): say what the editor's scrolling hides

Neither bar said anything about where the note ended: both painted the same
surface whether or not any of the note ran under them, so the editor read
as three stacked panels rather than one note. The formatting row had the
opposite silence — since F048 took the BottomAppBar away, its pinned close
button sat on nothing, and the control hidden underneath it gave no sign of
existing.

Each bar now paints a surface exactly while the note runs under it, and
none at the edge it is joined to — the same surface, which took taking the
app bar's elevation away as well as giving both the same role. The
formatting row marks its own edges: a hairline where its question changes
from paragraph to characters, and a small shadow over the controls still
scrolled under the close button, cast in whichever direction the brightness
allows. Both scroll views show a scrollbar while they move.

A filled chip resolves surfaceContainerLow, which on this seed is a
three-value step off surface and says nothing.

Closes F056.
```

## Summary

Four edges, two scroll views, one question — what is hidden, and does
anything say so.

**The bars.** Each paints a surface exactly while the note runs under it and
none at the edge it is joined to. One colour role for both,
`AppTheme.barSurface` (`surfaceContainerHigh`), and one scroll view behind
both readings. The top needed only its colour replaced — `AppBar` already
resolves `WidgetState.scrolledUnder` and already changed on it, just to
Material's `surfaceContainer` — and its elevation taken away, without which
the same role painted two different colours. The bottom needed the whole
mechanism, because nothing in Material says anything about a bar at the far
end of a scroll view.

**The formatting row.** A hairline between `Aa` and bold, and a small
gradient over the row's own last pixels while something is still hidden
under the close button. The close button itself wears nothing: in a row
where a fill means a style is on, a permanent one on the pinned control
reads as a style stuck on. Neither mark takes horizontal space, so at the
end of the row the close button is spaced like every other control.

**Both scroll views** carry a plain fading scrollbar.

**Three passes.** The first two were built from the user's description; the
third was built from detaield values they supplied, with every colour claim
defined rather than in pure text form. That pass moved the bar's role two
steps, took the app bar's elevation away, deleted the close button's surface,
replaced its shadow with a one-sided gradient that works in both brightnesses,
and took a disabled control's fill to nothing.
`40-log.md` carries the pixel values behind each.

## Changes

| File | What |
| --- | --- |
| `frontend/lib/core/theme/app_theme.dart` | `barSurface`, `editorAppBarBackground`, `scrolledUnderEdge`, `scrolledUnderEdgeWidth`, `controlGroupDivider`; a disabled action's fill goes to transparent |
| `.../note_editor/note_editor_screen.dart` | `_NoteScroll`, `_StripSurface`, `_noteRunsUnderStrip`, `_readScrollExtent`, and the app bar's `backgroundColor` and `scrolledUnderElevation` |
| `.../note_editor/widgets/markup_toolbar.dart` | `MarkupToolbar` becomes stateful and owns the row's `ScrollController`; new `_GroupDivider` and `_ScrolledUnderEdge` |
| `frontend/doc/architecture/editor-screen.md` | two new sections, and three corrections to `F048`'s |
| `frontend/test/notes/note_editor_screen_test.dart` | five cases |
| `frontend/test/notes/markup_toolbar_test.dart` | six cases |
| `frontend/test/notes/editor_bottom_bar_test.dart` | the disabled fill |
| `frontend/test/core/control_chrome_contrast_test.dart` | both strip surfaces per unfilled pair; the ladder itself |

The note's vertical scrollbar rides inside `_NoteScroll` with the metrics
reporting rather than sitting on its own. Same reason in both cases: the
editor's scroll view keeps its `ScrollController` private, so neither can
attach to one and both read the notifications instead. Putting them apart
would have meant two copies of the same plumbing that could disagree.

## Tests

`fvm flutter test` — **878 passing, none skipped, none failing**. `fvm
flutter analyze` clean. `fvm dart format .` applied (241 files, 0 changed).

The bars, in `note_editor_screen_test.dart`:

- `a note that fits leaves both bars bare` — both resolve to `surface`.
- `and the strip paints one while the note runs below it` — on a 60-line
  note the strip resolves to `AppTheme.barSurface`.
- `while the app bar, at the top of it, still paints none` — the same note,
  the other end, so the pair proves the rule is read from two sides rather
  than switched on globally.
- `and when it does paint, it paints the strip's colour` — the case a shared
  colour role does *not* buy, because `Material` blends the surface tint in
  at the app bar's own elevation. The helper reads what
  `ElevationOverlay.applySurfaceTint` produces rather than `Material.color`,
  which is what let the two drift while every test passed.
- `the note carries a scrollbar of its own` — worth a test because getting
  the controller-less wiring wrong shows up as *no scrollbar*, silently,
  rather than as an error.

The row, in `markup_toolbar_test.dart`:

- `a paragraph style and a character style are two questions` — exactly one
  hairline, no more than 1dp wide, between `Aa`'s right edge and bold's
  left, in `outlineVariant`.
- `the close button wears no fill of its own`.
- `and the row marks its edge while a control is hidden` — on a 320dp row.
- `over its own last pixels, so the spacing does not move` — the mark ends
  where the scroll view does, and the close button sits in the same place
  before and after the mark goes.
- `but not once the row has been scrolled to its end`.
- `a row that fits marks nothing from the start` — the case the post-frame
  read exists for.
- `the row carries a scrollbar for the part "../F056-scroll-aware-bar-surfaces"that is hidden`.

In `control_chrome_contrast_test.dart`, the two controls that paint no fill
are now checked against **both** surfaces the strip can be showing, and one
new case holds the ladder itself: the bar has to be a bigger step off the
note than `surfaceContainerLow` is, and a control has to stay a step off the
bar. That is the arithmetic the third pass turned on, in the one place that
would notice it drifting.

`B014`'s four keyboard cases still pass, so the strip still rides the
keyboard and still clears the gesture inset.

**What no test covers**, stated rather than implied:

- The bars' *transition* — that the surface arrives and leaves while the
  note is dragged, and that it is animated rather than snapping. Driving the
  AppFlowy list's scroll from a widget test was not attempted; the two end
  states are asserted and the movement between them was watched on a device.
- That either scrollbar actually *fades* rather than persisting. Their
  presence is asserted; their timing is Flutter's own default.
- **How strong the edge and the bar are.** The tests hold the ordering and
  the direction; the values were tuned against Keep's own pixels on a device
  and are recorded in `40-log.md`. Nothing would fail if someone halved
  them.

## What was checked on a device

On the Android emulator (`emulator-5554`, Android 16), debug build, this
branch, in both brightnesses — and measured rather than judged, because the
whole third pass turned on differences of a few values that an impression
cannot report. The sampled tables are in `40-log.md`.

The bars:

- **At the top of a long note:** the app bar is indistinguishable from the
  note, and the strip carries a clear band behind its circles.
- **At the bottom:** exactly the reverse.
- **The two paint the identical value**, which they did not before the
  elevation fix.
- **On a note that fits:** neither paints anything, and the screen reads as
  one note rather than three panels — which is the point of the task.
- **While typing:** the note grows past the strip and the strip's surface
  arrives without a scroll, which is what the second notification is for.
- **In dark** the step is larger than in light and the controls sit a clear
  step above it; in light the controls are faint on a painted bar, which is
  the trade the ladder makes and is what Keep looks like too.

The row:

- **The hairline reads as a separator and not as a control** — quiet enough
  to ignore, present enough to group the row three-and-three.
- **The edge reads as a shadow, not as a stripe** — at 8dp and 14% it did
  not, which is why it is 6dp and 8%.
- **It goes at the end of the scroll**, and with it gone the row reads as
  simply ending. That difference is the whole design, and it is the one part
  "../F056-scroll-aware-bar-surfaces"only the eye could have settled.
- **The spacing at the end of the scroll is even** — clear formatting and
  the close button sit the same distance apart as every other pair.
- **Both scrollbars appear under a finger and fade.** Captured mid-drag with
  `adb shell input motionevent`, since a `swipe` finishes before a
  screenshot can catch one. The note's thumb tracks plausibly despite its
  list reporting an estimated total extent.

## Follow-up

- **Adopting the bars' rule elsewhere is wiring, and is deliberately not
  done.** The notes list, labels and settings keep Flutter's defaults;
  nothing has been decided about how they should look
  (`10-description.md`, "Not in scope").
- **The two bars share a colour, not a clock.** The top's timing is
  Material's own and the bottom's is ours. Nothing has been seen to drift,
  and if anything ever does, that is where it will be.
- **`F014` is what makes the rest state matter.** Today "no surface" and
  `surface` look identical; once notes carry their own colour, the note's
  background is what should run behind both bars.
- **Keep dims a disabled control's glyph and keeps its chrome; we do the
  opposite.** Keep's disabled icon lands at about 1.05:1 against its own fill,
  which is nowhere near this project's 4.5:1 floor, so its rule cannot be
  adopted as it stands. `F048` is accepted and the disabled state was not one
  of the scenarios sent, so this is recorded rather than acted on. If it is
  ever revisited, the shape that satisfies both is chrome-stays plus an icon
  at `onSurfaceVariant`.
- **Our label chips are outlined, but should be filled.** The user's colour
  anchor — "what labels have as their background fill" — is therefore
  hypothetical in this app: `NoteLabelChips` builds a plain `ActionChip`,
  which is outlined. Nothing here depends on it, but if the chips ever go
  filled they should take `AppTheme.barSurface`, since that is the layer the
  anchor names.
