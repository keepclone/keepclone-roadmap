# Execution prompt — B013

Make a tap on the body of an editable note raise the soft keyboard, whether
or not the tap moves the caret.

Read first: `10-description.md` — especially "Why the tap is swallowed",
which names the exact call that is missing — then `30-plan.md`. The
diagnosis is settled; do not re-derive it from the package sources.

**F047 lands first.** It adds `autoFocus` to the same `AppFlowyEditor`. If
it is not yet done, stop and say so rather than doing both.

## What to change

Add `RaiseKeyboardOnTap`
(`frontend/lib/notes/presentation/note_editor/widgets/raise_keyboard_on_tap.dart`):
a `Listener` with `onPointerDown` only, which calls its callback when it is
`enabled` and `MediaQuery.viewInsetsOf(context).bottom == 0`. Wrap the
`AppFlowyEditor` in `_buildScreen` with it, passing `enabled: !readOnly` and
`() => session.editorState.service.keyboardService?.closeKeyboard()`.

Closing the connection is the fix: the editor's own tap handling re-attaches
it a moment later, and that attach is what calls `show()`. It is what the
desktop path already does through the keyboard service's `canTap`
interceptor, which the mobile selection service never consults.

## Constraints

- **Pointer down, not up**, and no `kTouchSlop` test. `30-plan.md` says why,
  and why `_TapNotice` must be left exactly as it is rather than shared
  with this.
- **Never enter the gesture arena.** A `GestureDetector` here would take
  caret placement, selection and scrolling with it.
- Do not fork or patch `appflowy_editor`, and do not add a dependency.
- Do not listen to `editorState.selectionNotifier` for this — it cannot
  tell a tap from an undo (`30-plan.md`, "Alternatives").
- Do not touch `EditorSession`.

## Tests

Six, listed in `30-plan.md`: four on the new widget in
`frontend/test/notes/raise_keyboard_on_tap_test.dart` (plain `testWidgets`,
no harness, `package:checks`) and two on the screen in
`frontend/test/notes/note_editor_screen_test.dart` (`testWithHarness`).

Know what they prove: the host always builds AppFlowy's **desktop**
selection service, which does not have this bug, so no automated test here
can fail for it. The widget tests are the regression guard for the part
this repo owns.

**The device check is part of the task**, not a nicety — the list is in
`30-plan.md`. Record what you saw in `40-log.md`. If you cannot reach a
device, say so and leave the task in `in-progress`.

## Done when

`fvm flutter analyze` is clean, `fvm flutter test` is green, the device
list is walked, and the finding is written into
`frontend/doc/architecture/things-that-bit-us.md` and
`frontend/doc/architecture/editor-screen.md`.
