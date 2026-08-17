# Execution Log — F056

## 2026-08-15 — how this task came to be executed out of order

It was `backlog`, unprepared, and depended on `F048`, which was sitting in
`review`. While reviewing `F048` on a device the user reported four things
in one message. One of them was this task, word for word: "the
surface/background color of appbar works (depending on scroll it is visible
or not) but for the bottom bar it never renders a surface no matter how it
is scrolled but it should work the same but only for the bottom". They asked
for all four without pausing.

It was built on `F048`'s branch, `style/F048-editor-control-chrome`, in the
same round.

**What was skipped:** `prepare`. There was no plan before the work.
`20-prompt.md` and `30-plan.md` were written afterwards and say so at the
top. The bars half of `10-description.md` was **not** touched, so the
criteria the work is measured against there are still the ones settled with
the user before any code existed.

**What was not skipped:** the criteria themselves. Every one is either
covered by a test or was checked on the device, and the two are kept apart
in `50-result.md`.

## 2026-08-15 — the open question, closed

`10-description.md` scored this task `ai_confidence: 4` for one reason:
nobody knew whether the AppFlowy scroll view could be read from at all. It
can, and the cheaper of the two routes works.

- The body's list is a `ScrollablePositionedList` vendored in
  `appflowy_editor 6.2.0` (`page_block_component.dart:96`). Its
  `ScrollController` is private to `_ScrollablePositionedListState`, so
  there is nothing to attach to — which rules out reading a controller and
  also rules out attaching a `Scrollbar` to one.
- `extentAfter` off the notifications is exact at the ends. Verified on the
  emulator: at the bottom of a long note the strip is bare and the app bar
  is painted; at the top the app bar is bare and the strip is painted; a
  note that fits leaves both bare. Both brightnesses.
- So `itemPositionsListener` — the fallback the description described, which
  would have meant the screen creating and owning an
  `EditorScrollController` and taking on its disposal — was not needed.
- `ScrollMetricsNotification` is dispatched through `scheduleMicrotask` and
  asserts it is not in the persistent-callbacks phase
  (`widgets/scroll_position.dart:676`, `:1080`), so calling `setState` from
  it is safe. Flutter's own `AppBar` does the same from its scroll listener.

## 2026-08-15 — what the top half needed, which was less than expected

Nothing about *when*. `AppBar` resolves `WidgetState.scrolledUnder` itself
and was already doing the right thing; the user confirmed as much. The only
change is which colour it resolves to, and `AppBar` looks at
`widget.backgroundColor` through `MaterialStateProperty.resolveAs` before
falling back to its own default (`material/app_bar.dart:900-915`) — so a
`WidgetStateColor` is a supported hook rather than a workaround.

This is also why the description's "one source of truth for both bars" is
only half honoured: the *colour* is one role in one file, but the top's
timing is still Material's own and the bottom's is ours. They cannot
disagree about the colour. They could in principle disagree about the
moment, and nothing was seen on the device — recorded here rather than
claimed as settled.

## 2026-08-15 — the formatting row's edges, and where they were nearly filed

The other three asks in the same message — a divider between `Aa` and bold,
a surface under the close button that shadows what scrolls beneath it, and a
scrollbar on each of the two scroll views — were built in the same round.

Filing them took three attempts, which is worth recording because the
mistake was mine:

1. They were first appended to `F048`'s own description, log and result.
   Wrong: `F048` had been reviewed and set to `done` by the user, and an
   accepted record is not somewhere to append work that came after it. All
   of it was backed out and `F048` now reads exactly as it was accepted.
2. A new task, `F056`, was drafted for them. The user stopped that: "do not
   create another task."
3. They live here. The task's title and abstract were widened to match —
   `id` never changes, but a title that no longer describes its contents
   makes the board lie.

### The colour ladder, and the correction inside it

The first reading of the report put the filled-label colour on the *close
button*. The user corrected it within the round: the **bars** take that
colour and the close button takes something else. That gives the screen four
layers, which is the thing worth writing down and is now in
`10-description.md` under "Four container roles".

`surfaceContainerLow` is what a filled `ActionChip` resolves —
`_ActionChipDefaultsM3.color`, elevated variant — which is where the user
pointed. Read out of the SDK rather than eyeballed.

### The shadow needed the row's own metrics

`MarkupToolbar` became stateful and owns the row's `ScrollController`: the
scrollbar needs one, and the close button needs `extentAfter` to know
whether it is covering anything. The listener alone is not enough — the
answer changes without a scroll when the strip's width changes — so there is
also a post-frame read, which is what makes a row wide enough for all eight
controls start with no shadow rather than acquire one on the first scroll.

The surface is a `Stack` sibling *behind* the button rather than an ancestor
around it, because the band is 32dp and the button's tap target is 48. That
is invisible in the widget but not in the test: the test finds it by where
it is painted — the one box behind the close button shorter than a control —
rather than by ancestry, and says so in a comment.

### The flash, retuned by the user

Not this task's, but it happened in the same file in the same round: the
user changed `_FlashOnPress` from 80/60 to **60/20**, so 160ms in all rather
than 280. `markup_toolbar_test.dart`'s samples were moved to match — they
now read inside `[0,60)`, `[60,80)`, `[80,140)` and `[140,160)` and once
past the end.

## 2026-08-15 — the emulator

The user released the Android emulator part
"../F056-scroll-aware-bar-surfaces"-way through, so this round was
checked on `emulator-5554` (Android 16) rather than rendered offscreen.
Worth every minute: two of the four asks are about behaviour under a finger
and could not have been judged any other way.

Housekeeping the emulator needed and got back afterwards: the soft keyboard
was disabled (it covered every dialog), rotation was locked to landscape to
force a short note to scroll, and the app's own theme preference was moved
from Light to Dark. All three restored — IME re-enabled, rotation back to
automatic, night mode off, app theme back to Light.

## 2026-08-15 — the third pass, against another user report

The user reviewed the built screen and reported that the design was still
wrong, and supplied a list of corrections: both bars at both ends of a note
in both brightnesses, and the formatting row partly and fully scrolled.

**The user's anchor holds exactly.** The painted bar and the filled label
chip are the same colour in both brightnesses, which is what they said in
the second pass. What does *not* hold is the token: `surfaceContainerLow`
is the role a filled chip resolves in the SDK, and on this app's amber seed
it is `(252,242,229)` against a `surface` of `(255,248,242)` — a
three-value step where Keep spends twenty-six. Following the token gave a
band nobody could see; following the *step* means `surfaceContainerHigh`,
which is also the last role that still leaves an enabled control's
`surfaceContainerHighest` above the bar.

**Control chrome does not change when the bar paints.** It is one
colour. The current implementation does not change either, so nothing to
do — but it is worth recording, because in light mode the chrome
`(228,228,230)` and the painted bar `(226,226,238)` are the same *value* and
differ only in hue, so the buttons all but vanish into a painted bar. Ours
keeps a visible step instead. That is a deliberate divergence.

### The two bars were painting different colours

Sampled on the emulator before any change: app bar `(242,230,212)`, strip
`(252,242,229)`. Both carry `AppTheme.barSurface`.

`AppBar` raises itself to `scrolledUnderElevation` (3 by default) once
content is under it, and `Material` runs `ElevationOverlay.applySurfaceTint`
over its colour at whatever elevation it has. So the role was shared and the
paint was not. `scrolledUnderElevation: 0` fixes it, and matches Keep, whose
painted bars are flat — sampled across the boundary, the step from bar to
note is immediate with no gradient.

**The widget test could not have caught this**, and did not: it read
`Material.color`, which is what the widget was *handed*. It now reads what
`applySurfaceTint` returns.

### Give the pinned close button no surface

This was the largest correction. in the formatting row the close button
sits on the same band as everything else; the only thing at the boundary is
a gradient over the last ~10px, and it is absent in the fully-scrolled
screenshot. In light: `226 → 221 → 217 → 211`, then a hard step back
to `226` at the boundary — a shadow cast leftwards by the edge. Sampled in
dark, the same gradient *lightens*: `(35,38,47) → (40,43,52) → (46,49,56)`.

That settles two things a shadow alone could not. A `BoxShadow` is black, so
it is invisible in dark — ours was. And a shadow blurs on all four sides
however you offset it, which ours did: sampled around the old pad, it cast
above, below and to the right as well. What is wanted is one gradient at one
edge, and it belongs on the *row*, not under the button.

So `pinnedControlSurface` is gone, the pad with it, and the close button is
now an ordinary `_FlashOnPress`. The mark is `_ScrolledUnderEdge`, a
`Positioned` overlay on the scrolling row that takes no width.

**Tuned on the device, twice.** At 8dp and 14% it read as a stripe painted
down the row rather than as a shadow — measured `255 → 222`, Δ33, against
the desired Δ15. At 6dp and 8% it measures `255 → 236` in light and `23 → 38` in
dark.

### One consequence that had to be handled

`F048` gave a disabled action `surfaceContainerLow`, on the premise that the
fill "drops to nearly the surface behind it". With `barSurface` moved to
`surfaceContainerHigh`, that fill is now *lighter* than a painted strip — a
disabled control would have been the brightest thing in the row. The fill is
now `Colors.transparent`, which is what `F048`'s own wording described and
is right against either surface.

Keep does something else here: its disabled control keeps the full chrome
and only dims the glyph, to about 1.05:1 — far under this project's 4.5:1
floor. Not adopted, and recorded rather than acted on, because `F048` is
accepted and the disabled state is not one of the scenarios the user sent.

## 2026-08-15 — verified

`fvm flutter test` 878 passing, `fvm flutter analyze` clean,
`fvm dart format .` applied (241 files, 0 changed).

On the emulator, in both brightnesses, every reading taken as a pixel value
rather than as an impression:

| | note | app bar | strip | control chrome |
| --- | --- | --- | --- | --- |
| light, at top | `(255,248,242)` | bare | `(241,231,217)` | `(235,225,212)` |
| light, at bottom | `(255,248,242)` | `(241,231,217)` | bare | `(235,225,212)` |
| dark, at top | `(23,19,11)` | bare | `(46,41,33)` | `(57,52,43)` |
| dark, at bottom | `(23,19,11)` | `(46,41,33)` | bare | `(57,52,43)` |

Both bars paint the identical value, which is what the elevation fix was
for. The row's edge measures `255 → 236` in light and `23 → 38` in dark,
present with a control hidden and gone at the end of the scroll, with the
spacing before the close button unchanged either way. Both scrollbars
appear under a finger — captured mid-drag with `input motionevent`, since a
`swipe` completes before a screenshot can catch one — and fade after.
`B014`'s keyboard tests still pass and the strip still rides the keyboard.

The emulator's app theme was moved to Dark for the second half and put back
to Light afterwards, which is where the user left it.

Status → `review`.
