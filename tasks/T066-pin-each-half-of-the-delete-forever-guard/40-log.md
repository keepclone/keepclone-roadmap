# Log

## Baseline (e1a18cb, before any edit)

- `fvm flutter test test/notes/list/trash_view_test.dart`: 43 passed.
- `fvm flutter analyze`: no issues.

## A tap cannot reach the handler's guard on Delete forever

The first shape of test 1 was two taps with no pump between them, like
the Restore test beside it. With `if (_busy) return;` removed from `_once`
it still passed. The cause is Flutter's Navigator, in
`NavigatorState._cancelActivePointers` (navigator.dart). When a route is
pushed between frames, it sets its overlay's `RenderAbsorbPointer` to
absorbing straight away and cancels the active pointers. The first tap
pushes the question, so the second tap in the same frame is absorbed.
After the next frame the buttons are drawn off and the barrier is up.
So in the real app, no tap reaches the handler's guard on Delete forever.
Restore pushes no route, which is why its two-tap test does reach it.

The guard is still meant for two calls in one frame. Test 1 therefore
calls the list's own handler twice, through `TrashView.onDeleteForever`,
instead of tapping. The plan's first test changed from "tap twice" to
"call twice" for this reason.

## Each half seen red on its own

- Removed `if (_busy) return;` from `_once` in `trash_actions.dart`.
  "a second Delete forever that reaches the handler while the first is
  out ..." went red: `Expected: exactly one matching candidate / Actual:
  Found 2 widgets with type "AlertDialog"`. The Restore second-tap test
  also went red.
- Replaced `widget.busy ? null : () => ...` with the bare closure on
  `onDeleteForever` in `trash_view.dart`. "while one Delete forever is
  out, every other is drawn off" went red: `Expected: null / Actual:
  <Closure: () => void>`. The Restore test's check on all of cell b's
  buttons also went red.

Both halves were present. No production code changed.
