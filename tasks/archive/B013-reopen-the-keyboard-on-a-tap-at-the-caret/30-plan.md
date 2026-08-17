# Plan — B013

## Analysis

`10-description.md` carries the diagnosis under "Why the tap is swallowed":
the tap does reach the editor and does update the selection, but
`NonDeltaTextInputService.attach` short-circuits on an unchanged
`TextEditingValue` and never calls `TextInputConnection.show()`. Read it
before reading this; the plan does not repeat the chain.

Two things in it decide the fix:

- The desktop path is already correct, and it is correct **because
  something closes the IME connection before the editor re-attaches it** —
  the keyboard service's own `canTap` interceptor
  (`keyboard_service_widget.dart:58-66`). The mobile selection service
  never consults that interceptor. So the fix is to reproduce, from this
  repo, what the desktop path gets for free.
- `closeKeyboard()` is public API on `AppFlowyKeyboardService`
  (`keyboard_service.dart:44`), reachable as
  `editorState.service.keyboardService?.closeKeyboard()`. It calls
  `textInputService.close()`, which nulls the held value
  (`non_delta_input_service.dart:136-142`) — so the attach that the
  editor's own tap handling performs a moment later passes the guard and
  reaches `show()`.

### Why the hook fires on pointer *down*

The editor acts on `onTapUp` on Android (`_onTapUpAndroid`) and on
`onTapDown` on desktop. A hook on pointer-up would therefore run *after*
the desktop attach and close the keyboard it had just shown. Pointer-down
precedes both: Flutter dispatches a pointer event to the render objects in
the hit-test path before `GestureBinding` — added last by
`GestureBinding.hitTestInView` (`gestures/binding.dart:444-446`) — routes
it to the recognisers and sweeps the arena (`:529-538`). A `Listener`
always sees the down first, on either platform.

This is also why `_TapNotice` cannot be shared. It speaks *after* the fact
and so must know the pointer came up near where it went down; this hook
must run *before* the editor's own tap handling and so fires on the way
down, with no slop test. One abstraction over two different events would
fit neither. Leave `_TapNotice` alone.

### Why it only acts while the keyboard is down

Closing and re-attaching the IME on every tap would hide and re-show the
keyboard mid-typing. Gate on `MediaQuery.viewInsetsOf(context).bottom == 0`.
On Linux and web that inset is always zero, so the widget lands the editor
in exactly the state the desktop interceptor already produces — no
behaviour change there.

### Alternatives, and why not

- **`SystemChannels.textInput.invokeMethod<void>('TextInput.show')`** — one
  line, no connection churn. It reaches around the editor and does nothing
  at all if no client is attached. Keep it as the fallback if the
  close-and-re-attach visibly flickers on a device.
- **Listening to `editorState.selectionNotifier` instead of the pointer** —
  no gesture involvement at all, but it cannot tell a tap from undo, from a
  version arriving from the account, or from the mobile cursor-handle drag
  (which sets `selectionExtraInfoDoNotAttachTextService`). It would raise
  the keyboard when the user did not ask for it. Rejected.
- **Patching or forking the package** — the fix is eight lines in this
  repo and survives an upgrade. Rejected.

## Implementation Strategy

A small widget of its own that observes a touch without taking it, and a
callback the screen supplies. The widget knows about pointers and the
keyboard inset; it knows nothing about editors, which is what makes it
testable without one.

```dart
// lib/notes/presentation/note_editor/widgets/raise_keyboard_on_tap.dart
class RaiseKeyboardOnTap extends StatelessWidget {
  const RaiseKeyboardOnTap({
    super.key,
    required this.enabled,
    required this.onTouchWhileClosed,
    required this.child,
  });
  ...
}
```

- `Listener(onPointerDown: ...)` only, `behavior` left at its default so
  the pointer keeps going to the editor.
- Fires `onTouchWhileClosed` when `enabled` and
  `MediaQuery.viewInsetsOf(context).bottom == 0`.
- The screen passes
  `() => session.editorState.service.keyboardService?.closeKeyboard()` and
  `enabled: !readOnly`. The `?.` is load-bearing: `EditorService`
  resolves the service through a `GlobalKey` and returns null before the
  editor is laid out (`editor_service.dart:20-27`).

It goes between `HashtagLabelPicker` and `AppFlowyEditor` in `_buildScreen`
(`note_editor_screen.dart:190-213`). That covers the title too, since the
title is the editor's `header` — harmless: with the keyboard down
AppFlowy's connection is idle or belongs to no client, and
`TextInputConnection.close()` does nothing when it is not the current
client; the `TextField` then opens its own and shows it.

Its doc comment carries the *why*: a tap that does not move the caret
recomputes the same `TextEditingValue`, and AppFlowy's text input service
returns early on one.

## Files to Modify

- `frontend/lib/notes/presentation/note_editor/widgets/raise_keyboard_on_tap.dart`
  (new).
- `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart` —
  wrap the `AppFlowyEditor` (`:195`).
- `frontend/test/notes/raise_keyboard_on_tap_test.dart` (new).
- `frontend/test/notes/note_editor_screen_test.dart` — the two screen-level
  tests below.
- `frontend/doc/architecture/things-that-bit-us.md` — one bullet: AppFlowy's
  text input service does not re-show the keyboard for an unchanged
  `TextEditingValue`, the desktop path hides that behind its `canTap`
  interceptor, and the mobile one never consults it.
- `frontend/doc/architecture/editor-screen.md` — beside the `_TapNotice`
  reasoning: the screen now carries two `Listener`s for two different
  reasons, one on the way down and one on the way up.

## Tests

**`fvm flutter test` cannot fail for the on-device bug.** The desktop
selection service is what a Linux host builds
(`selection_service_widget.dart:45`, resolved through `dart:io`), and it
already closes the connection on tap-down. Split the coverage accordingly.

**`test/notes/raise_keyboard_on_tap_test.dart`** — plain `testWidgets`, no
harness, with a comment saying why (the pattern is
`test/notes/markup_toolbar_test.dart:8-9`). `package:checks`. Mount the
widget over a `GestureDetector` child inside a `MediaQuery` whose
`viewInsets` the test controls:

1. "a touch on a closed keyboard asks for it back" — one call.
2. "a touch while the keyboard is up asks for nothing" —
   `viewInsets: EdgeInsets.only(bottom: 300)`, no call.
3. "a note that may not be written asks for nothing" — `enabled: false`, no
   call.
4. "the child still gets the tap" — the child's own `GestureDetector` fires
   as well, which is the guard against absorbing the pointer.

These are the tests that fail without the implementation.

**`test/notes/note_editor_screen_test.dart`** — `testWithHarness`,
`package:checks`:

5. "tapping the body asks for the keyboard again" — open an editable note,
   tap the body, `tester.testTextInput.hide()` (which models Android's
   dismiss: it flips the flag and tells the app nothing), tap the same
   place, `check(tester.testTextInput.isVisible).isTrue()`. State in the
   test that on the host this holds through the desktop selection service
   either way — it records the contract, and (1)-(4) are what catch a
   regression.
6. "a trashed note is tapped without asking for a keyboard" — assert
   `check(tester.widget<RaiseKeyboardOnTap>(...).enabled).isFalse()`, not
   `isVisible`: the editor's own keyboard service attaches the IME on a
   read-only selection change too, so `isVisible` is not a clean signal
   there. `check(editor.editable).isFalse()` at `:133-135` is the same
   move.

**By hand, on a device or emulator** — this is the part the suite cannot
do, and it is required before the task moves to review:

- the four-step sequence from `10-description.md`, and the empty note that
  is its worst case;
- a tap while the keyboard is already up does not flicker it;
- the caret still lands where tapped, selection and scrolling unchanged;
- the title still raises the keyboard;
- a trashed note raises none.

## Task Checklist

1. Write `RaiseKeyboardOnTap` with its doc comment.
2. Wrap the `AppFlowyEditor` in `_buildScreen`, wiring `enabled: !readOnly`
   and the `closeKeyboard` closure.
3. Tests (1)-(6).
4. `fvm dart format .`, `fvm flutter analyze`, `fvm flutter test`.
5. Run the manual list above; record what was seen in `40-log.md`.
6. Update the two architecture docs.

## Risks

- **The pointer-down close lands on a scroll, not a tap.** With the
  keyboard down the connection is idle, and the next selection change
  re-attaches it; nothing is typed in between. Accepted rather than
  guarded, because a slop test would have to wait for the pointer to come
  up, which is too late (see above).
- **`close()` also calls `keepEditorFocusNotifier.reset()`**
  (`non_delta_input_service.dart:137`). Nothing in `lib/` raises that
  counter, and resetting zero to zero notifies nobody. If a package popover
  ever holds focus through it, this would end the hold.
- **The dispatch-order assumption.** If Flutter ever routed recognisers
  before listeners, the keyboard would simply not reopen — today's
  behaviour, not a new fault.
- **`viewInsets` lags the keyboard's hide animation**, so a tap during that
  animation may not re-show. Tapping again works.
