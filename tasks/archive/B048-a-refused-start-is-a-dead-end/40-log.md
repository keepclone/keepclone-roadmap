# B048 — log

## Start

Branch `fix/B048-a-refused-start-is-a-dead-end` cut from `2f34edc0`
(`main` at that commit), in an isolated worktree.

## Decisions, and whose they are

The lead confirmed the plan's veto list as defaults, open to the
maintainer's veto at accept (2026-09-26):

```yaml
split:        the way off the device leaves for a task of its own; here
              CoreUnavailable gets a sentence and no button
retries:      two automatic ones, after 1 s and 3 s, for
              secureStoreUnavailable only
try_again:    one start per press
meanwhile:    spinner + "Starting…"; after a failed attempt, "The
              phone's keystore is slow to answer. Still trying…"
sentences:    the plan's table; none renders the thrown value; each
              failed attempt logged once at WARNING
theme_read:   stays first
core:         unchanged
```

## Baseline at 2f34edc0

```yaml
fvm dart format .:        clean
fvm flutter analyze:      No issues found
fvm flutter test:         +1624, all passed
new tests at the base:    9 of the 10 new phase_route_test claims red
  (the three-start sentence, the no-press retry, Try again, the pause
  lines, secureStoreRefused, CoreUnavailable, answered-otherwise, the
  thrown value - found "the core did not start: CoreRefused(...)" -
  and the WARNING log); "a route gone during a pause sends nothing"
  green at the base, trivially: no retry, no timer. As written in
  round 1 it pumped 5 s after dispose and so proved nothing about the
  cancel; round 2 below replaced it
cairn arch check:         10 notices, all under core/doc/slices, unused
  may_depend_on; untouched by this task
```

## Tip

`89c3a728` on `fix/B048-a-refused-start-is-a-dead-end`, one commit on
`2f34edc0`. Gate at the tip: format no changes, analyze clean,
+1633 all passed, route test +21, greps and diff-stat as the plan
says, `cairn context mobile/lib/start_screen.dart` names the trap.

## Deviations from the plan

- `mobile/doc/architecture.md`: besides the shape tree, its closing
  paragraph described "the probe that is left"; rewritten to the start
  screen (keep docs true). `app.md`'s theme-mode section named the
  probe too, and now links the new trap.
- The CoreUnavailable log line spells kind and message in the route
  (`_described`): the generated `CoreUnavailable` has no `toString`,
  so "the refusal's toString" would have logged "Instance of ...".
- The emulator step's APK was a debug build (`flutter build apk
  --debug`), over a fresh `cargo ndk` release `.so`: the emulator
  carried a debug APK and the restore APK is debug, so the same
  signing and data survived `adb install -r`.

## The emulator step (sdk_gphone16k_x86_64, dev-keys image)

`adb root` works; `keystore2` is pid 274. Freezing it stalls the
plugin's first call on a cold start, confirmed first on the installed
26eabe0 APK: it drew "the core did not start: CoreRefused(Failure
.secureStoreUnavailable(message: the keystore did not answer))".

On the B048 APK:

```yaml
run_1_frozen_throughout:
  launch: 21:00:53.3 ("keepclone 0.1.0 starting")
  refusals logged: 21:01:00.3, 21:01:06.4, 21:01:14.5 - three WARNING
    lines, one per start. Each start costs one 5 s read (settle stops
    at the first failing read), plus the 1 s and 3 s pauses: the
    sentence lands ~21 s after launch
  during the pauses: spinner, "Starting…", the "slow to answer" line
  after the third: the keystore sentence and Try again
  thawed, Try again pressed: the connect screen (this emulator has no
  account)
run_2_thawed_after_the_first_refusal:
  one WARNING line; the connect screen with no press
anr: none logged in the events buffer during either run (the buffer
  holds three from 19:43-20:09, before this task)
restored: 26eabe0 debug APK reinstalled, keystore2 in state S, adb
  unroot, adb reverse tcp:8080 tcp:8080
```

## Review round 1 (on 89c3a728): tests and docs only

New tip `dcb097be` (amended; still one commit on `2f34edc0`,
`Closes B048`). `main.dart` and `start_screen.dart` unchanged.

```yaml
1_one_start_per_try_again:
  test: "a refused Try again sends one start and no pause" -
    refusals: 4; after the press, 4 starts, no "slow" line, and the
    keystore sentence again
  mutation: _tryAgain's body -> await _startTryingAgainAlone()
  result: red (that test alone); reverted
2_dispose_cancels_the_pause:
  test: renamed "a route gone during a pause leaves no pause pending";
    the 5 s pump after dispose is gone, so a timer left behind is
    still pending when the test ends
  mutation: `_pause?.cancel()` removed from dispose (the other belts -
    _endPause(false) and the mounted read in the timer - kept)
  result: red alone - "A Timer is still pending even after the widget
    tree was disposed."; reverted
3_mounted_guard_before_the_phase:
  test: "a start that lands after the route is gone draws nothing",
    over a test-file fake (_HeldStart) whose Start reply the test
    completes after disposing the route; checks Start and Phase were
    sent and PhaseRoute logged nothing
  mutation: the `if (mounted)` around setState(() => _phase = phase)
    removed
  result: red - the debug setState-after-dispose error is caught by
    _attempt's `on Object` and logged as "a start was refused:
    setState() called after dispose()"; reverted
  note: FakeCoreClient answers at once and got no new member
    (Boundaries), so the held reply is a fake in the test file
4_doc: app.md's logging sentence now says CoreRefused is written
  through its toString and CoreUnavailable by kind and message
```

Gate at `dcb097be`: format no changes, analyze clean, `flutter test`
+1635 all passed, route test +23, the greps and the boundary diff-stat
empty as the plan says, `cairn arch check` the same 10 core notices,
`cairn context mobile/lib/start_screen.dart` names the trap.

Review round 2 (dcb097be): accept; the three mutations each caught alone; the catch-all finding filed for the next batch (the start catch should cover startSession only).
