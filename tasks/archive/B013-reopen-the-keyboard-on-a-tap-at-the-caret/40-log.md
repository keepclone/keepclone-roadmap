# Execution log — B013

## 2026-08-15 — start

`ready → in-progress`, on branch
`fix/B013-reopen-the-keyboard-on-a-tap-at-the-caret`.

Dependency checked first: F047 is `done`, so `autoFocus` is already on the
`AppFlowyEditor` and this task only adds the tap hook beside it.

Diagnosis taken as settled from `10-description.md`; the plan's two API
claims were re-checked against the pinned package rather than assumed:

- `AppFlowyKeyboardService.closeKeyboard()` is public
  (`keyboard_service.dart:44`).
- `EditorService.keyboardService` resolves through a `GlobalKey` and returns
  null when the editor is not laid out (`editor_service.dart:18-27`), which
  is what makes the `?.` in the closure load-bearing rather than defensive.

## Implementation

`RaiseKeyboardOnTap` as planned: a `Listener` with `onPointerDown` only,
which calls its callback while `enabled` and the bottom view inset is zero.
Disabled it returns its child unwrapped, the way `_TapNotice` does.

Wired between `HashtagLabelPicker` and `AppFlowyEditor` with
`enabled: !readOnly`. The closure the plan spells out inline became
`_dropKeyboardConnection(session)` on the state: three chained getters and a
guarded call read badly as an argument, and the method has somewhere to put
the reason the `?.` is there. Rebuilt and re-walked the four-step sequence on
the device afterwards rather than assuming a rename is a rename.

Tests (1)-(6) written as planned. One deviation, in the widget test only:
the tap is aimed at the child `GestureDetector` rather than at the
`SizedBox` inside it. Tapping the box passes but prints a hit-test warning
on every run — the box is not in the hit-test path, the opaque detector
above it is — and a warning that is expected is a warning nobody reads.

`fvm flutter analyze` clean. `fvm flutter test`: 818 passing, no failures.

## The device check

Emulator `emulator-5554` (Android 16, API 36), against the backend already
running on `:8080`. Keyboard state read as `mInputShown` out of
`dumpsys input_method`, which is what `tool/golden_path_check.py` uses.

**Walked twice, once with the fix parked in a stash**, because no test on
this host can fail for the bug and "the keyboard came up" is only evidence
if it can be shown not to have come up before.

Before (fix stashed, same APK otherwise):

| step                                        | keyboard |
| ------------------------------------------- | -------- |
| open a short existing note                  | down     |
| tap the white space under the body          | **up**   |
| dismiss                                     | down     |
| tap the same white space                    | **down** |
| tap the white space again                   | **down** |

That is the reported bug, reproduced exactly.

After (fix restored, rebuilt, reinstalled): the same three taps each raise
the keyboard, and so does a fourth and fifth. Then, on the fixed build:

- **an empty note** — created with `+`, keyboard dismissed, body tapped:
  raised. Dismissed and tapped again: raised. Third time: raised. This is
  the case that had no way back except the title.
- **the title** still raises it.
- **no flicker while typing**: with the keyboard up, tapping the body again
  leaves it up.
- **the caret still lands where it is tapped**: tapped between the first and
  second letter of `ded`, typed `X`, got `dXed`.
- **scrolling is unchanged**: on a note of 45 lines, a drag with the
  keyboard down scrolls the body and raises nothing.
- **a trashed note** shows "Notes in Trash cannot be edited." and refuses
  every keystroke.

## Two findings from the device, both left as they are

**A drag on a note too short to scroll now raises the keyboard.** Measured
both ways: before the fix a fling on a three-word note left the keyboard
down, after it the keyboard comes up. The gesture ends where the caret
already is, the editor emits the selection anyway, and the connection this
closed lets the attach through. `30-plan.md` accepted the scroll risk in a
weaker form ("closes an idle connection"); the observed form is this. Not
guarded, because every guard needs the pointer to come up, and a hook on
pointer-up would close the connection the desktop path raises on pointer-
down — which on desktop is not a keyboard but the ability to type at all.
Written into the widget's doc comment and into `editor-screen.md`.

**A read-only note raises a keyboard on tap, and did before this too.**
Verified on the parked build: identical. `AppFlowyEditor` attaches the IME
on a read-only selection change of its own accord, so the tap that raises
the trash notice raises an inert keyboard with it — the document refuses
every keystroke, checked by typing into it. Out of this task's scope; it is
in `50-result.md` under follow-up, and it is why test (6) asserts on
`enabled` rather than on `testTextInput.isVisible`.

## Documentation

`things-that-bit-us.md` — the swallowed attach, and separately why no test
on this host can fail for it. `editor-screen.md` — a section beside the
`_TapNotice` reasoning: two `Listener`s, one on the way down and one on the
way up, and why they are not one widget; plus the two consequences above.

`in-progress → review`.

## 2026-08-15 — back from review

`review → in-progress`. Reported: with the keyboard already up, a tap in the
body closes and re-opens it. True, and it is the gate that was wrong, not the
idea.

**A `Scaffold` removes the bottom view inset from the `MediaQuery` it gives
its body** (`scaffold.dart:2760`, `removeBottomInset: _resizeToAvoidBottom
Inset`) — the body has already been resized around the keyboard, so counting
the inset again would double it. So `MediaQuery.viewInsetsOf(context).bottom`
inside the editor reads zero whether the keyboard is up or down, the gate
never held, and every tap mid-typing closed the connection and let the editor
re-attach it.

The question now goes to `View.of(context).viewInsets.bottom` — the window's
own inset, which nothing between here and the screen can remove. Desktop and
web still read zero always, so nothing changes there.

**Both checks that passed were too weak, and each is fixed:**

- The unit test wrapped the widget in its own `MediaQuery`, which is exactly
  the ancestor a `Scaffold` would have replaced. A fifth case mounts the
  widget in a `Scaffold` body the way the screen does, and fails on the old
  implementation. The other four now set `tester.view.viewInsets`, which is
  what the widget actually reads.
- The device check asked `mInputShown` *after* the tap, and it was still
  true — the keyboard had gone down and come back inside a second. Reading
  `ImeTracker` out of `logcat` around the tap shows the difference plainly:
  before, `onRequestHide` then `onRequestShow` then `onShown`; after, no IME
  event at all.

Re-walked on the device afterwards: the four-step sequence still raises the
keyboard on every tap, the caret still lands where tapped (`ded` → `dXed`),
and a tap while the keyboard is up now logs nothing.

`fvm flutter analyze` clean, `fvm flutter test` 819 passing.

`in-progress → review`.
