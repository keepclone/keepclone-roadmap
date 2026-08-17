# Result — B013

## Commit

```text
fix(editor): let a tap bring the keyboard back where the caret already is

A tap that did not move the caret raised nothing: AppFlowy's text
input service returns early for a `TextEditingValue` it already
holds, and the call that shows the keyboard sits below that return.
Every tap in the white space of a short note lands on the same
position, so the second one was swallowed, and an empty note could
not be typed into again except through the title. Closing the
connection on the way down is what the desktop path already gets
from its own gesture interceptor.
```

## Summary

`RaiseKeyboardOnTap` wraps the body editor and, while the keyboard is down,
closes the IME connection on pointer-down. It raises nothing itself — the
editor's own tap handling re-attaches a moment later, and that attach is
what calls `show()`. It only has to be *allowed* to run: left alone,
`NonDeltaTextInputService.attach` returns at its first line for an unchanged
value, and `TextInputConnection.show()` is four lines below it.

This is what the desktop path does already, through the keyboard service's
`canTap` interceptor. The mobile selection service keeps an interceptor list
and never consults it, which is why the bug is Android-only — and why no
test on a Linux host can fail for it (`SelectionServiceWidget` picks its
service through `dart:io`).

A `Listener` and not a `GestureDetector`: a recogniser here would enter the
arena and take caret placement, selection and scrolling with it. On the way
*down* and not the way up: the editor acts on tap-up on Android and tap-down
on desktop, so a hook on the way up would close the connection the desktop
path had just raised — there, not a keyboard but the ability to type at all.

Whether the keyboard is down is asked of `View.of(context).viewInsets`, not
of a `MediaQuery`. A `Scaffold` removes the bottom view inset from the
`MediaQuery` it hands its body, so the first version of this gate never held
and every tap mid-typing closed and re-opened the keyboard. That was caught
in review and is written up in `things-that-bit-us.md`.

## Changes

- `frontend/lib/notes/presentation/note_editor/widgets/raise_keyboard_on_tap.dart`
  (new) — 30 lines of widget and a doc comment carrying the why. Disabled it
  returns its child unwrapped, as `_TapNotice` does.
- `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart` —
  the wrapper between `HashtagLabelPicker` and `AppFlowyEditor`, with
  `enabled: !readOnly`, and `_dropKeyboardConnection` behind it. The `?.` in
  that method is load-bearing: the keyboard service is reached through a
  `GlobalKey` and is null until the editor is laid out.
- `frontend/test/notes/raise_keyboard_on_tap_test.dart` (new) — five cases.
- `frontend/test/notes/note_editor_screen_test.dart` — two cases.
- `frontend/doc/architecture/things-that-bit-us.md`,
  `frontend/doc/architecture/editor-screen.md` — see Documentation.

Not touched, deliberately: `EditorSession`, `_TapNotice`, the title field,
and `appflowy_editor` itself. No new dependency.

## Tests

`fvm flutter test` — 819 tests, all passing. `fvm flutter analyze` clean.

Five on the widget, which are the ones that can fail for this change. All
set `tester.view.viewInsets`, because that is what the widget reads:

1. *a touch on a closed keyboard asks for it back* — one call.
2. *a touch while the keyboard is up asks for nothing* — inset 300, no call.
3. *a note that may not be written asks for nothing* — `enabled: false`.
4. *the child still gets the tap* — the child's own detector fires too,
   which is the guard against absorbing the pointer.
5. *a `Scaffold` does not hide the open keyboard from it* — the same as (2),
   mounted in a `Scaffold` body the way the screen mounts it. This is the
   case the first version failed, and (2) on its own did not catch it.

Two on the screen:

5. *tapping the body asks for the keyboard again* — records the contract.
   On this host it holds through AppFlowy's desktop selection service either
   way; the test says so in a comment.
6. *a trashed note is tapped without asking for a keyboard* — asserts the
   `enabled` flag, not `testTextInput.isVisible`, for the reason under
   follow-up.

**On a device** (`emulator-5554`, Android 16), walked twice: once with the
fix parked in a stash, once with it restored, because no automated test here
can fail for the bug. Parked, the second and third tap in the white space
left the keyboard down — the reported bug, exactly. Restored, every tap
raises it, on a short note and on an empty one, repeatedly and without going
via the title. Also checked on the device: the caret still lands where it is
tapped (`ded` → `dXed`), a 45-line note still scrolls with the keyboard
down, the title still raises it, and a trashed note refuses every keystroke.
`40-log.md` has the step-by-step.

**A tap while the keyboard is up is checked in `logcat`, not in
`dumpsys`.** `mInputShown` reads true either side of a keyboard that went
down and came back inside a second, which is how the first version of the
gate passed a device check and still flickered. `ImeTracker` names it:
before the fix, `onRequestHide` → `onRequestShow` → `onShown` around the
tap; after it, no IME event at all.

## Documentation

- `things-that-bit-us.md` — two entries: the swallowed attach and what hides
  it on desktop, and separately that a test host always builds the desktop
  selection service, so anything about mobile selection or the IME is
  verified on a device.
- `editor-screen.md` — "A tap always brings the keyboard back": what the
  wrapper does, why the screen now carries two `Listener`s for two different
  reasons and why they are not one widget, and the two consequences below.

No ADR is affected: nothing changes what the server sees, what is stored, or
how a version arriving under a live editor is handled.

## Follow-up

- **A read-only note raises an inert keyboard on tap.** Verified as
  pre-existing on the parked build: `AppFlowyEditor` attaches the IME on a
  read-only selection change of its own accord, so a tap on a trashed note
  raises the trash notice *and* a keyboard the document refuses every
  keystroke from. Out of scope here and left alone. Worth a task of its own;
  the fix would be the screen closing the connection when the note is
  read-only, which is this widget with its condition inverted.
- **A drag on a note too short to scroll now raises the keyboard.** The
  gesture ends where the caret already is, and the connection this closed
  lets the attach through; before the change it raised nothing. On a note
  long enough to scroll the scroll wins and nothing is raised. Accepted:
  every guard would need the pointer to come up, which is too late for the
  desktop path. Recorded in the widget's doc comment and in
  `editor-screen.md` rather than silently.
