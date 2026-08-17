# Analysis

All three problems come from the same place — a widget test's fake clock —
and none of them is a bug in the app. What is wrong is that the setup gives
no signal: the first is easy to write, the second hides the first, and the
third makes a test pass while proving nothing.

# Implementation Strategy

- **The timeout** goes in `test/flutter_test_config.dart`, the hook
  `flutter test` runs around the whole suite, so no test file has to opt in.
  `AutomatedTestWidgetsFlutterBinding.defaultTestTimeout` is a settable
  field.
- **The reader** is a function in the existing test support, over
  `tester.runAsync`, which is what steps outside the fake clock.
- **The teardown helper** is a function beside `tearDownHarness`, checked
  rather than assumed, because a backgrounded app cannot be popped.

Documentation is not an afterthought here — it is most of the fix. The
entries go next to the fake-clock trap already recorded there, because they
are the same trap seen from three sides.

# Files to Modify

- `frontend/test/flutter_test_config.dart` (new)
- `frontend/test/support/test_harness.dart`
- `frontend/test/app_test.dart`
- `frontend/doc/architecture.md`

# Task Checklist

- [x] A deadlocked widget test fails in 30s, naming itself.
- [x] `readWatched(tester, stream)` reads a watched query.
- [x] `closeAnyOpenEditor(tester)` settles a screen before teardown.
- [x] All three documented in `frontend/doc/architecture.md`.
- [x] `fvm flutter analyze` and `fvm flutter test`.

# Risks

- A 30-second timeout could make a genuinely slow test flaky. The whole
  suite is ~80 seconds for 770 tests, so the margin is large; the number
  lives in one file if it ever needs raising.
