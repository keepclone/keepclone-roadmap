# Execution log — B014

## 2026-08-15 — start

`ready → in-progress`, on branch `fix/B014-bottom-bar-under-the-keyboard`.
No dependencies to check: `depends_on` is empty.

The diagnosis in `10-description.md` is taken as settled, but its one load-
bearing claim was re-checked against the pinned SDK first, because `B013`
was sent back from review for getting exactly this wrong in the neighbouring
slot: **a `Scaffold` removes the bottom view inset from the `MediaQuery` it
hands its body**, so anything reading `MediaQuery.viewInsetsOf` down there
reads zero. If it did the same for `bottomNavigationBar`, the whole plan
would be a no-op.

It does not. In Flutter 3.32.0 (`material/scaffold.dart`):

- `_addIfNonNull` takes `removeBottomInset` with a default of `false`
  (:2834) and only then calls `removeViewInsets(removeBottom: true)` (:2843).
- The body passes `removeBottomInset: _resizeToAvoidBottomInset` (:2946) —
  true here. The `bottomNavigationBar` slot passes it not at all (:3079-3089),
  so it takes the default and keeps `viewInsets`.
- Both slots pass `maintainBottomViewPadding: !_resizeToAvoidBottomInset`,
  i.e. false here, so nothing restores `padding.bottom` under an open
  keyboard and `BottomAppBar`'s own `SafeArea` contributes nothing then.

The layout arithmetic the plan rests on is also as quoted (:1057-1063 and
:1091-1094):

```
bottomNavigationBarTop = max(0, size.height - bottomWidgetsHeight)
contentBottom          = max(0, size.height - max(minInsets.bottom,
                                                  bottomWidgetsHeight))
minInsets.bottom       = viewInsets.bottom   (:3141-3143, resize on)
```

so padding the slot's child by `K` makes `bottomWidgetsHeight = S + K`,
which is `>= minInsets.bottom`, and both lines collapse to `H - K - S`. One
padding, both halves.

The file has also moved since `30-plan.md` was written: `B013` landed
`RaiseKeyboardOnTap` in the body, so `bottomNavigationBar:` is at :232
rather than :217 and `_bottomStrip` at :340 rather than :314. Nothing the
plan says about either changed; only the line numbers did.

Next: `_AboveTheKeyboard` around the `bottomNavigationBar:` argument, then
the widget tests.

## Implementation

`_AboveTheKeyboard` added at the end of `note_editor_screen.dart` and
wrapped around `_bottomStrip(...)`, as planned. `_bottomStrip` itself is
untouched, so both rows are lifted by the one wrapper.

Four tests rather than the planned two, in a
`group('the bottom strip and the keyboard')`. Both extra cases earn their
place: the markup toolbar is asserted rather than argued for, since the
acceptance criteria name both rows; and the keyboard-down case pins the
behaviour the fix must not change.

The keyboard is injected through a `MediaQuery` wrapping the screen, not
through `tester.view.viewInsets` — `FakeViewPadding` is in physical pixels
and would be scaled by the view's `devicePixelRatio`. Note this is the
opposite of what `B013`'s widget does: that one reads `View.of` because a
`Scaffold` had removed the inset from the context it sits in. Both are
right, because the two slots are treated differently by the Scaffold; the
entry in `things-that-bit-us.md` now says so in one place.

**The first version of the caret test was worthless and was rewritten.** It
asserted `body.bottom <= bar.top`, per the plan, and passed against the
unpatched screen: with the bug the body stops at the top of the keyboard and
the bar is below the keyboard, so the two do not overlap either — there is a
keyboard's height between them. Only the *equality* separates the two
layouts, and that is what it asserts now. Found by running the new tests
against the unpatched file, which is the only reason it was caught.

Run with the fix stashed, the three keyboard-up cases now fail (`600.0`
against the expected `300.0` for the strip, and the body's bottom against
the bar's top); the keyboard-down case passes either way, as a regression
guard should.

`fvm flutter test`: 823 passing, 0 failing. `fvm flutter analyze`: no
issues. `fvm dart format .`: nothing to reformat.

## The device check

Emulator `emulator-5554`, Android 16 (API 36), 1080x2400 at density 480. No
backend needed — nothing here touches sync.

**Before, on a build with the fix stashed** (`before-keyboard-up.png`): with
the keyboard up there is no bar on screen at all. Not clipped, not partly
covered — the body runs down to the keyboard's top edge with its last line
cut in half by it, and every control on the strip is behind the keyboard.
The reported bug, reproduced.

**After**: the strip sits directly on the keyboard, whole, with all six
controls tappable while typing. Measured off the screenshots: keyboard top
1503, strip 1263-1502, screen 2400 — the strip is exactly its own height
above the keyboard. Also checked, each on the device:

- the underlined-A button swaps in the markup toolbar in the same place, and
  its close button gives the action bar back;
- with the keyboard down the strip returns to the screen edge, clear of the
  gesture bar, exactly as before the change;
- typing 23 lines past the fold keeps the caret line visible: it sits
  immediately above the strip, so the editor's auto-scroll is now scrolling
  into a viewport that ends where the strip begins.

**Criterion 3 is met in substance and not to the frame, and this is
measured, not estimated.** The transitions were screen-recorded and every
frame measured (`track.py`: keyboard top from a full-width row mean, the
strip's edges from a row mean between x=600 and x=900, where neither text
nor icon reaches).

| build | closing | opening |
| --- | --- | --- |
| debug | gap of 86, 276, 147 px over 3 frames | strip partly behind the keyboard for ~7 frames, up to 164 px of it |
| profile | gap of 98, 60 px over 2 frames | same shape, up to ~90 px |

The strip *does* ride the keyboard — it is never left at the screen edge and
never jumps — but the system's IME surface leads the insets the app is told
about by a frame or two, so on the way down a band of note background trails
the keyboard and on the way up the strip's lower edge is briefly covered.
Halving between debug and profile says a good part of it is debug-build
jank on an emulator; the residue is the compositor, not this padding, and
nothing in the app's reach moves it. An `AnimatedPadding` would make it
worse, which is what `30-plan.md` already said. Recorded in
`editor-screen.md` and under follow-up rather than left for the next person
to rediscover.

The emulator was left on a rebuilt profile APK with the fix in it.

## Documentation

`things-that-bit-us.md` — the `Scaffold` surprise, deliberately placed
against the `B013` entry above it, since the two slots need opposite
treatment and that is the confusing part; plus the half that is easy to
delete by accident, the body's bottom. `editor-screen.md` — a paragraph in
the bottom-bar section covering both rows, what the padding does twice, that
it only works in the `Scaffold` slot, and the animation limit.

`in-progress → review`.
