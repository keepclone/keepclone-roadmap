# Reopen the keyboard when the tap lands where the caret already is

# Abstract

A tap that does not move the caret leaves the keyboard closed, and an empty
note cannot get it back

# Context

Tapping the body or the title of an open note raises the keyboard. That
works — but only when the tap moves the caret. A tap that resolves to the
position the caret already holds does nothing, so the keyboard stays closed
and the note looks unresponsive.

This is not an edge case, because of how a tap in empty space resolves. A
short note leaves most of the editor blank, and a tap anywhere below the
last line, or to the right of the last character, puts the caret at the end
of the document — the same place every such tap resolves to. The observed
sequence:

1. Open an existing note. Keyboard closed.
2. Tap the white space under the body. Caret goes to the end, keyboard
   opens.
3. Close the keyboard.
4. Tap the white space again. Caret is already there, so nothing happens
   and the keyboard stays down.

Tapping *inside* the text recovers, because that moves the caret. On an
**empty** note there is no text to tap: once the keyboard is dismissed the
body cannot be reached at all, and the only way back is to tap the title and
then tap the body again.

# Why the tap is swallowed

Neither of the two guesses this task started with. AppFlowy *does* re-emit
the selection, and the editor's focus node never loses focus. What is
missing is the one call that raises the IME.

`appflowy_editor` 6.2.0, in order:

1. On Android a tap ends in `_onTapUpAndroid`
   (`mobile_selection_service.dart:727-744`), which calls
   `editorState.updateSelectionWithReason(..., reason: uiEvent)` — even
   when the position is the one the caret already holds.
2. `selectionNotifier` is a `PropertyValueNotifier`, which notifies on
   every assignment rather than on a change (`property_notifier.dart:23-26`),
   so the listeners do run. The selection is not suppressed.
3. `KeyboardServiceWidgetState._onSelectionChanged`
   (`keyboard_service_widget.dart:201-231`) therefore runs, and calls
   `_attachTextInputService(selection)`.
4. `NonDeltaTextInputService.attach` returns at its first line when the
   incoming `TextEditingValue` equals the one it already holds — same text,
   same offsets, same composing range (`non_delta_input_service.dart:72-76`).
   `TextInputConnection.show()` sits four lines below that return
   (`:88-90`), so **it is never called** and the keyboard stays down.

Dismissing the keyboard on Android hides the IME without closing the
connection or clearing the selection, so the value the second tap
recomputes is byte-for-byte the one that early return compares against.

Two consequences worth having written down:

- **It cannot happen on desktop or web.** There the tap goes through
  `desktop_selection_service.dart:245-253`, which consults the registered
  gesture interceptors — and the keyboard service registers one whose
  `canTap` does `focusNode.requestFocus(); textInputService.close();`
  (`keyboard_service_widget.dart:58-66`). That `close()` nulls the held
  value, so the following attach always passes the guard and shows the
  keyboard. The mobile selection service keeps an interceptor list and
  never consults `canTap` (`mobile_selection_service.dart:78, 500-507`).
- **It is why the title still works.** Flutter's own `EditableText`
  re-shows unconditionally when a connection already exists
  (`editable_text.dart:3817-3856`), which is exactly the branch AppFlowy's
  service does not have.

The editor is `AppFlowyEditor` with `editorState` owned by `EditorSession`
(`note_editor_screen.dart:195`); the title is a plain `TextField` in the
editor's header (`note_editor_screen.dart:427`). The screen already wraps
the editor in a `Listener` for the trash notice
(`note_editor_screen.dart:358`), and the comment there records why a
`Listener` rather than a `GestureDetector` — the editor's own recognisers
win the arena — which is the same constraint any fix here has to respect.

# Goal

A tap on the body or the title of an editable note raises the keyboard,
whether or not the tap moves the caret.

# Acceptance Criteria

- With the keyboard dismissed, tapping the body raises it again, including
  when the tap resolves to the caret's current position.
- The same holds for a tap below the last line and to the right of the last
  character, which is where a short note's white space resolves.
- On an empty note the body can be tapped to raise the keyboard, repeatedly,
  without going via the title.
- The same holds for the title field.
- Caret placement, text selection and scrolling behave exactly as they do
  now — the fix must not absorb the pointer away from the editor's own
  recognisers (`note_editor_screen.dart:346-357`).
- A note that opens read-only raises no keyboard, as now.
- Covered by a widget test that drives the tap and asserts the editor holds
  focus afterwards.

# Evidence

- User report, 2026-08-15, with the four-step sequence above and the empty
  note as its worst case
- `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart:195-213`
  — the editor and its header/footer
- `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart:346-397`
  — `_TapNotice`, and why a `Listener` is what can observe a tap here
- The package sources named under "Why the tap is swallowed", read at the
  pinned 6.2.0 in the pub cache

# Notes

The bug lives on the mobile code path only, and `fvm flutter test` cannot
reach that path: `SelectionServiceWidget` picks its service with
`PlatformExtension.isDesktopOrWeb`, which resolves through
`universal_platform` to `dart:io` rather than to `defaultTargetPlatform`,
so a test host always builds the desktop service. Acceptance therefore
rests on the widget tests for the part this repo owns plus a manual check
on a device; `30-plan.md` says which is which.
