# Plan — B014

## Analysis

The cause is in `10-description.md`. What matters for the plan is the two
numbers `_ScaffoldLayout` computes
(`packages/flutter/lib/src/material/scaffold.dart`, Flutter 3.32.0):

```
bottomNavigationBarTop = size.height - bottomWidgetsHeight
contentBottom          = size.height - max(minInsets.bottom, bottomWidgetsHeight)
```

`bottomWidgetsHeight` is the **laid-out height of the widget in the slot**;
`minInsets.bottom` is `viewInsets.bottom`, the keyboard. Today, with a strip
of height `S` and a keyboard of height `K`:

| | today | wanted |
| --- | --- | --- |
| strip top | `H - S` (behind the keyboard) | `H - K - S` |
| body bottom | `H - K` (behind the strip) | `H - K - S` |

Padding the slot's widget by `K` at the bottom makes its laid-out height
`S + K`, so both lines become `H - K - S` at once. One change, both
acceptance criteria — the strip is over the keyboard and the body ends
exactly where the strip begins. Nothing has to reach into the editor's
scroll container, and nothing has to guess a height.

**Why the caret stays visible.** AppFlowyEditor scrolls the caret into its
own viewport on every selection change (`scroll_service_widget.dart`,
`_onSelectionChanged` → `startAutoScroll`). That viewport is the Scaffold's
body, whose bottom the padding has just raised to the top of the strip. So
the line being typed is scrolled to a region that no longer includes the
strip. Nothing new is needed; the check is that `contentBottom` moved, which
is what the second widget test asserts.

**Why the keyboard's animation is covered.** `viewInsets.bottom` arrives as a
sequence of values while the IME animates, and the padding is read from
`MediaQuery.viewInsetsOf`, so the strip is re-laid-out on each one and rides
the keyboard up and down. No `AnimatedPadding`: a second animation over the
platform's own would lag it.

**`MediaQuery` reaches the slot.** `Scaffold._addIfNonNull` passes
`removeBottomInset: false` for `bottomNavigationBar`, so `viewInsets` is
intact in that subtree, and `maintainBottomViewPadding` is false there, so
`padding.bottom` is 0 while the keyboard is up and `BottomAppBar`'s own
`SafeArea` adds nothing. With the keyboard down, `viewInsets.bottom` is 0 and
that `SafeArea` supplies the gesture inset as it does today. Both ends
already behave; only the middle is missing.

## Implementation Strategy

A small private widget in `note_editor_screen.dart`, per
`frontend/CLAUDE.md` ("small private `Widget` classes, not private methods
returning a `Widget`"):

```dart
class _AboveTheKeyboard extends StatelessWidget {
  const _AboveTheKeyboard({required this.child});
  final Widget child;
  @override
  Widget build(BuildContext context) => Padding(
    padding: EdgeInsets.only(bottom: MediaQuery.viewInsetsOf(context).bottom),
    child: child,
  );
}
```

used as `bottomNavigationBar: _AboveTheKeyboard(child: _bottomStrip(...))`.

Its doc comment carries the surprise: `Scaffold` does not do this, and the
padding is load-bearing twice — position *and* the body's bottom.

## Files to Modify

| File | Region |
| --- | --- |
| `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart` | the `bottomNavigationBar:` argument (~217-221) and one new private widget at the end of the file. `_bottomStrip` (~314-343) is unchanged. |
| `frontend/test/notes/note_editor_screen_test.dart` | two new `testWithHarness` cases |
| `frontend/doc/architecture/things-that-bit-us.md` | a short entry: `Scaffold` does not lift its `bottomNavigationBar` over the keyboard, and padding the slot fixes the body's bottom at the same time |
| `frontend/doc/architecture/editor-screen.md` | one sentence under "The editor's bottom bar" (~95) saying the strip rides the keyboard inset |

Deliberately untouched: `android/app/src/main/AndroidManifest.xml`,
`editor_bottom_bar.dart`, `markup_toolbar.dart`, `app_theme.dart`.

**Collision note.** `F047` (focus the body on a new note) and `B013` (reopen
the keyboard on a tap at the caret) land in the same file. They work on
`initState`, the `body:` argument (~185-216) and `_TapNotice`; this task
touches only the `bottomNavigationBar:` argument and appends a private
widget. `F048` rewrites `editor_bottom_bar.dart` and `markup_toolbar.dart`
and the `AppBar.actions` list — none of them.

## Tests

Both in `frontend/test/notes/note_editor_screen_test.dart`, with
`testWithHarness` and `package:checks`. Inject the keyboard by wrapping the
screen in a `MediaQuery` that copies the ambient data:

```dart
Builder(
  builder: (context) => MediaQuery(
    data: MediaQuery.of(context).copyWith(
      viewInsets: const EdgeInsets.only(bottom: 300),
    ),
    child: const NoteEditorScreen(noteId: ...),
  ),
)
```

Prefer this over `tester.view.viewInsets`, whose `FakeViewPadding` is in
physical pixels and would be silently scaled by the test view's
`devicePixelRatio`.

1. **`the strip sits on top of the keyboard, not behind it`** — with a
   300-high bottom inset, `tester.getBottomLeft(find.byType(EditorBottomBar))
   .dy` equals the screen height minus 300. Assert against
   `tester.view.physicalSize` / `devicePixelRatio` rather than a literal.
2. **`the body stops where the strip starts, so the caret is not covered`**
   — the bottom of `find.byType(AppFlowyEditor)` **equals** the top of
   `find.byType(EditorBottomBar)`. This is the caret criterion expressed as a
   layout fact; the editor's own auto-scroll then has a viewport that ends
   above the strip.

   *Corrected during execution.* This first said "at or above", which passes
   on the broken layout as well: with the bug the body stops at the top of
   the keyboard and the strip is *below* the keyboard, so the two do not
   overlap — they are a keyboard's height apart. Only equality separates the
   two layouts.

Existing tests to keep green: `note_editor_screen_test.dart` and
`editor_bottom_bar_test.dart` both mount the strip with no bottom inset,
where the padding is 0 and nothing moves.

**Only a device can show** that Android reports the IME insets while the
keyboard animates rather than in one jump, i.e. acceptance criterion 3 (no
gap, no flash). Check it by hand, or on the `tool/golden_path_check.py` run,
and record the result in `50-result.md`.

## Task Checklist

1. Add `_AboveTheKeyboard` and wrap the `bottomNavigationBar:` argument.
2. Add the two widget tests.
3. `cd frontend && fvm flutter test && fvm flutter analyze && fvm dart format .`
4. Check the keyboard by hand on a device or emulator; note what was seen.
5. Add the `Scaffold` surprise to
   `frontend/doc/architecture/things-that-bit-us.md`, and the one sentence to
   `editor-screen.md`.
6. Write `50-result.md` with the commit proposal
   (`fix(editor): keep the bottom strip above the keyboard`).

## Risks

- **The strip could grow taller than the screen leaves room for.** It cannot
  here: `bottomNavigationBarTop` is clamped at 0 and the strip is one row of
  icons. No mitigation needed, but do not add a fixed height on the way.
- **`extendBody` is false and must stay false.** Turning it on would put the
  body back under the strip and undo the caret half of the fix.
- **A later change that moves the strip out of the `Scaffold` slot** loses
  this entirely. The doc comment is the guard.
