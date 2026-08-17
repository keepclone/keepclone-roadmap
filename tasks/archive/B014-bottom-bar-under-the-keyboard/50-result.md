# Result — B014

## Commit

```text
fix(editor): keep the bottom strip above the keyboard

A Scaffold positions its bottomNavigationBar against its own bottom
edge and reads the keyboard inset only for the body and the floating
action button, so the editor's strip rendered behind the keyboard —
on the one screen where the keyboard is up the whole time, which
left add, colour, undo, redo, more and the whole markup toolbar
unreachable exactly when they were wanted. Padding the widget in the
slot fixes both halves at once, because the Scaffold measures the
padded child: the strip lands on top of the keyboard, and the body
stops where the strip begins instead of running on behind it.

B014
```

## Summary

`_AboveTheKeyboard` pads whatever is in the `bottomNavigationBar` slot by
`MediaQuery.viewInsetsOf(context).bottom`. That is the whole change in
`lib/`.

The padding is load-bearing twice, and the second half is the one worth
knowing. `_ScaffoldLayout` positions the slot at `size.height -
bottomWidgetsHeight` and computes the body's bottom as `size.height -
max(minInsets.bottom, bottomWidgetsHeight)`, where `bottomWidgetsHeight` is
the laid-out height of the widget in the slot and `minInsets.bottom` is the
keyboard. Padding by `K` makes that height `S + K`, so both lines collapse to
`H - K - S`: the strip is lifted onto the keyboard *and* the body gives up
exactly the strip's height, which is what keeps the line being typed visible.
Delete the padding and the caret goes back under the strip with it.

Both rows are fixed by the one wrapper, because `_bottomStrip` returns
either the action bar or the markup toolbar into the same slot. Neither
widget file changes, so `F048` can still rewrite them.

**The premise was re-checked before anything was written**, because `B013`
was sent back from review for getting the neighbouring slot wrong. A
`Scaffold` removes the bottom view inset from the `MediaQuery` it hands its
*body* — so a widget down there reads zero and has to ask `View.of` instead —
but it passes `removeBottomInset` not at all for `bottomNavigationBar`,
which takes the default of false and keeps `viewInsets` intact. The two
slots need opposite treatment; that is now one entry in
`things-that-bit-us.md`, written against the `B013` entry above it.

Untouched, deliberately: `AndroidManifest.xml` (`adjustResize` was already
set and was never the cause), `resizeToAvoidBottomInset`, `editor_bottom_bar
.dart`, `markup_toolbar.dart`. No `SafeArea` was added — `BottomAppBar` has
one, and a second would double the gesture inset with the keyboard down. No
new dependency.

## Changes

- `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart` —
  `_AboveTheKeyboard` at the end of the file, wrapped around the
  `bottomNavigationBar:` argument. Its doc comment carries why a Scaffold
  does not do this, why the padding matters twice, and that moving the strip
  out of the slot loses the inset with it.
- `frontend/test/notes/note_editor_screen_test.dart` — four cases and two
  helpers.
- `frontend/doc/architecture/things-that-bit-us.md`,
  `frontend/doc/architecture/editor-screen.md` — see Documentation.

## Tests

`fvm flutter test` — 823 tests, all passing. `fvm flutter analyze` clean,
`fvm dart format .` leaves the tree unchanged.

Four new cases, in `group('the bottom strip and the keyboard')`. The
keyboard is injected by wrapping the screen in a `MediaQuery`, not through
`tester.view.viewInsets`, whose `FakeViewPadding` is in physical pixels and
would be scaled by the view's `devicePixelRatio`:

1. *the strip sits on top of the keyboard, not behind it* — the bar's bottom
   is the screen height less the inset.
2. *the body stops where the strip starts, so the caret is not covered* —
   the editor's bottom **equals** the bar's top.
3. *the markup toolbar is lifted the same way* — the criteria name both rows,
   so the second one is asserted rather than argued for.
4. *with no keyboard the strip stays at the screen edge* — a regression guard
   on the behaviour the fix must not change.

**Run against the unpatched screen, (1), (2) and (3) fail and (4) passes**,
which is the check that they can fail for this bug at all.

(2) is the one worth flagging to a reviewer. As `30-plan.md` specified it —
the body's bottom *at or above* the bar's top — it passed on the broken
layout too: with the bug the body stops at the top of the keyboard and the
bar sits below the keyboard, so they do not overlap, they are a keyboard's
height apart. Only equality distinguishes the two layouts. It was caught by
running the new tests against the stashed fix, not by reading them.

**On the device** (`emulator-5554`, Android 16, 1080x2400), walked twice,
once with the fix stashed and once with it in, on profile builds both times:

- **Before**: with the keyboard up there is no strip on screen at all — the
  body runs down to the keyboard's top edge with its last line cut in half,
  and every control is behind the keyboard. The report, reproduced.
- **After**: the strip sits directly on the keyboard, whole and tappable
  while typing (keyboard top 1503, strip 1263-1502 of a 2400 screen — its own
  height above the keyboard, to the pixel). The markup toolbar arrives in the
  same place and gives the bar back. With the keyboard down the strip is at
  the screen edge, clear of the gesture bar, as before. Typing 23 lines past
  the fold keeps the caret line visible immediately above the strip.

**Acceptance criterion 3 is met in substance but not to the frame, and this
is the part that was only visible on a device.** Both transitions were
screen-recorded and every frame measured. The strip rides the keyboard —
never left at the screen edge, never jumping — but the system's IME surface
leads the insets the app is told about by a frame or two, so closing trails a
band of note background behind the keyboard (98 px then 60 px, two frames, on
a profile build) and opening leaves the strip's lower edge briefly covered
(up to ~90 px). A debug build roughly doubles both, which says much of it is
build-and-emulator jank; the residue is the compositor rather than this
padding, and no `AnimatedPadding` would help — a second animation over the
platform's own only lags it further. Numbers per frame are in `40-log.md`.

## Documentation

- `things-that-bit-us.md` — that a `Scaffold` never lifts its
  `bottomNavigationBar` over the keyboard, placed directly against the
  `B013` entry about the *body*, since the trap is that the two slots need
  opposite treatment; plus the half that is easy to delete by accident, the
  body's bottom moving with it.
- `editor-screen.md` — a paragraph in the bottom-bar section: both rows ride
  the inset, the padding does two jobs, it only works while the strip is in
  the Scaffold's slot, and the animation limit above.

No ADR is affected: nothing changes what the server sees, what is stored, or
how a record is handled. `tool/golden_path_check.py` is unchanged — no local
schema and no step of the golden path moved.

## Follow-up

- **The last frames of the IME animation.** Closing the keyboard shows a
  narrow band of background under the strip for about two frames, and
  opening covers its lower edge for about as long. Fixing it properly means
  driving the strip from Android's `WindowInsetsAnimation` rather than from
  the inset Flutter publishes, which is an engine-level concern and well out
  of this task. Measured, documented, and left.
- **`F048` will strip the `BottomAppBar` out of both rows.** The wrapper is
  in `note_editor_screen.dart` and not inside either row precisely so that
  task deletes nothing of this. Whatever replaces the rows must stay in the
  `Scaffold`'s slot, or the inset is gone.
