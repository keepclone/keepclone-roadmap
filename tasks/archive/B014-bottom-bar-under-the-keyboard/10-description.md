# Keep the editor's bottom bar above the keyboard

# Abstract

The bar the editor is driven from is covered by the keyboard the moment
typing starts

# Context

`EditorBottomBar` is the editor's control surface — add, colour, formatting,
undo, redo and the more menu (`F003`) — and the markup toolbar shares the
same strip (`F004`). It is mounted as the `Scaffold`'s
`bottomNavigationBar` (`note_editor_screen.dart:217`).

On a device it renders *behind* the soft keyboard: as soon as the user is
typing, which is the whole time they are in this screen, every control on
the bar is unreachable. The markup toolbar is worse off than the rest —
formatting is something you reach for mid-sentence, with the keyboard up,
and there is no state in which it is both wanted and visible.

The strip has to sit directly above the keyboard while one is up, and above
the system gesture inset when there is not, the way Keep's does.

# Goal

The bottom strip — action bar or markup toolbar — is always visible above
the keyboard.

# Acceptance Criteria

- With the keyboard up, the bottom strip renders immediately above it, fully
  visible, and no part of it is behind the keyboard.
- With the keyboard down, the strip sits at the bottom of the screen,
  clear of the system navigation and gesture insets.
- The strip moves with the keyboard as it opens and closes, without leaving
  a gap or a flash of the wrong layout.
- The body still scrolls to the caret with the keyboard up: raising it must
  not hide the line being typed behind the strip.
- Both rows behave the same, since the screen swaps one for the other in
  place (`note_editor_screen.dart:314-343`).
- Verified on Android through `tool/golden_path_check.py`'s device run or by
  hand; a widget test covers whatever inset rule the fix introduces.

# Evidence

- User report, 2026-08-15: "bottom bar renders under the keyboard but should
  render above it"
- `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart:217-221`
  — the strip as `bottomNavigationBar`
- `frontend/lib/notes/presentation/note_editor/widgets/editor_bottom_bar.dart:102`
  — the `BottomAppBar` it builds
- `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart:49-54`
  — why the two rows share one strip

# Cause

**`Scaffold` never lifts its `bottomNavigationBar` above the keyboard.**
`_ScaffoldLayout.performLayout` takes `bottom = size.height` — the Scaffold's
own box, the whole screen — and positions the bar at
`bottom - bottomWidgetsHeight`. `minInsets.bottom`, which is where
`resizeToAvoidBottomInset` puts `viewInsets.bottom`, is read only for
`contentBottom` (the **body**) and for the floating action button. The bar is
never moved by it
(`packages/flutter/lib/src/material/scaffold.dart:1045-1096`, Flutter 3.32.0).

The other three suspects are innocent:

- **The Android manifest is already right.** `windowSoftInputMode` is
  `adjustResize` (`android/app/src/main/AndroidManifest.xml:14`). It is also
  beside the point: Flutter reports the IME as `viewInsets.bottom` on a
  full-height window rather than shrinking the window — which is the only
  reason `resizeToAvoidBottomInset` has anything to avoid — and from
  `targetSdk = 35` (Flutter 3.32's default) Android 15 enforces edge-to-edge,
  so the window will not be resized on any recent device.
- **`SafeArea` is fine.** `BottomAppBar` wraps its child in one
  (`material/bottom_app_bar.dart`), and the Scaffold hands the strip a
  `MediaQuery` whose `padding.bottom` is already 0 while the keyboard is up,
  so it contributes nothing then and the gesture inset when the keyboard is
  down.
- **`AppFlowyEditor` is fine.** It scrolls the caret into its own viewport
  (`scroll_service_widget.dart`), and that viewport is the Scaffold's body,
  which *is* inset by the keyboard.

The same fact explains the caret risk: with the keyboard up the body already
stops at the top of the keyboard, so a strip lifted on top of the keyboard
would cover the last lines of the body unless the strip's height is added to
what the body gives up.
