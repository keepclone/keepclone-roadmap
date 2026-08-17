# Commit

```text
test(frontend): make a stuck widget test fail instead of hang

A deadlocked widget test used to print nothing for ten minutes. The suite
now times out at 30 seconds and names the test, and the two ways into
that deadlock have supported alternatives: `readWatched` for a watched
query, `closeAnyOpenEditor` for a screen that has to settle before its
world is torn down.
```

# Summary

Nothing here changes the app. It changes what happens when a widget test
goes wrong, which had been: nothing, for ten minutes.

# Changes

- `test/flutter_test_config.dart` (new) — the hook `flutter test` runs
  around the whole suite, setting
  `AutomatedTestWidgetsFlutterBinding.defaultTestTimeout` to 30 seconds. No
  test file opts in.
- `test/support/test_harness.dart` — `readWatched(tester, stream)`, which
  reads a watched query through `tester.runAsync`; and
  `closeAnyOpenEditor(tester)`, which pops an editor so its note settles
  while the database and the record handlers are still there.
- `test/app_test.dart` — `unmountApp` closes an open editor first.
- `frontend/doc/architecture.md` — four entries under "a few things that bit
  us" (the stream deadlock, the ten-minute default, the backgrounded-app
  pop, and `Future.value()` as a placeholder), and a short orientation at
  the top of Testing.

# Tests

`fvm flutter analyze` clean; `fvm flutter test` 770 passing, 10 skipped (no
backend up for the integration tests). Verified by probe that a deadlocked
test now fails at 30s naming itself, where it previously ran until killed.

# Documentation

`frontend/doc/architecture.md`, which is where the existing fake-clock trap
is already recorded — these sit next to it because they are the same trap
from three sides.

# Follow-up

- The settle that fails during app teardown (`App.dispose` unbinds the
  record handlers while a session is still settling) is documented rather
  than fixed. It is harmless as long as `_AppState` is only disposed when
  the process ends — worth a task if that ever stops being true.

# Revision — 2026-08-14

`F011` falsified `readWatched` on its first call, and it is now deleted.
The probe behind it was wrong: `runAsync` steps *outside* the fake clock,
but a drift stream's emission timer sits *in* the fake zone's queue, so
stepping outside cannot fire it — the helper hung and was caught by this
task's own 30-second timeout. The acceptance criterion "a supported way to
read a watched query" is met differently: await the future twin (`getNote`,
a plain select) or assert through the widget tree; a stream's own contract
belongs in a VM test, where the clock is real.

Two of this task's conventions also stopped being conventions: widget tests
are now written with `testWithHarness` (`test/support/test_harness.dart`),
which owns the teardown ordering and the editor-close in one `finally`; and
the binding this task's `flutter_test_config.dart` initialises no longer
reaches `test/integration/`, which has a config of its own — the suite-wide
binding's `HttpOverrides` had made those tests silently skip against a
healthy backend (`F011`'s log has the probe).
