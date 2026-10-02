# B048 — result

## Commit

```text
fix(mobile): try the start again when the keystore is slow, and say why

A keystore that did not answer within 5 s at start left the phone on a
screen printing the thrown refusal, with nothing to press, although a
second start re-reads both entries and usually passes. The route now
sends the start again on its own twice, after 1 s and 3 s, while the
screen says it is still trying; then it offers Try again, one start
per press. Every refusal at start has a fixed sentence and none shows
the thrown value; a core that is not there gets no button, since
Command.start cannot bring it back. Each refused start is logged once.

Closes B048
```

## Summary

`PhaseRoute` owns the attempts; the new `lib/start_screen.dart` draws
the starting and stopped states and owns the sentence table
(`StartStop`). Only `secureStoreUnavailable` is retried unasked. The
phase wins over a stopped start whichever arrives first. The theme
read's order and timeout, the adapter, the core and the sign-in
screens are untouched.

## Changes

```yaml
mobile/lib/start_screen.dart (new):
  StartStop: keystoreSilent / keystoreRefused / noCore / other, each
    with its sentence, whether it offers Try again, and whether the
    route retries it unasked; StartStop.of classifies a thrown value
  StartScreen: spinner + "Starting…" (+ the slow line once a start
    has failed), or the sentence and Try again
mobile/lib/main.dart:
  _PhaseRouteState: the attempt loop (1 s, 3 s pauses; a pause is a
    Timer the dispose cancels and whose future answers false), Try
    again as one attempt, one WARNING per refused start under
    Logger('PhaseRoute'); _Probe and the rendered refusal gone
mobile/test/phase_route_test.dart:
  the old "says so" test replaced by ten claims over FakeCoreClient
  (no new member): three starts then the sentence; a second start
  that lands needs no press; Try again after the retries reaches the
  phase with one start; the pause lines; secureStoreRefused once and
  Try again; CoreUnavailable once and no button; answered-otherwise;
  no thrown value rendered; one WARNING per refusal; a route gone
  during a pause leaves no timer pending; a refused Try again sends one
  start and no pause; a start landing after dispose draws and logs
  nothing (over _HeldStart, a test-file fake holding the Start reply)
mobile/doc/slices/app/app.md: file table; routing section without the
  probe; "A start the keystore did not answer is sent again"; trap
  "The theme read Dart gave up on still holds the keystore" binding
  main.dart and start_screen.dart
mobile/doc/architecture/settings.md: the 1 s is Dart's give-up, not
  the call's end, with a link to the trap
mobile/doc/architecture.md: shape tree gains start_screen.dart; the
  closing probe paragraph describes the start screen
```

## Tests

```yaml
fvm dart format .:          no changes
fvm flutter analyze:        No issues found
fvm flutter test:           +1635 all passed at dcb097be (base +1624;
  -1 +12)
test/phase_route_test.dart: +23 all passed. Red at 2f34edc0: the nine
  claims of round 1 but the dispose one. Red under a mutation each:
  Try again running the three-start loop ("a refused Try again sends
  one start and no pause"); no timer cancel on dispose ("a route gone
  during a pause leaves no pause pending"); no mounted guard before
  the phase's setState ("a start that lands after the route is gone
  draws nothing")
cairn arch check:           10 notices, all core/ unused may_depend_on,
  untouched by this task
greps:                      "the core did not start" and _Probe gone;
  the keystore sentence on one line of start_screen.dart
git diff --stat main -- core mobile/lib/core mobile/lib/auth: empty
cairn context mobile/lib/start_screen.dart: names the new trap
```

### The emulator step: it works

On `sdk_gphone16k_x86_64` (dev-keys; `adb root` allowed) freezing
`keystore2` stalls `flutter_secure_storage`'s first call on a cold
start, so the slow keystore is reproducible on demand. Run 1 (frozen
throughout): three refusals, one WARNING line each (launch +7 s, +13 s,
+21 s), the slow line during the pauses, then the sentence and Try
again; thawed, Try again reached the connect screen. Run 2 (thawed
after the first refusal): the connect screen with no press, one
WARNING line. No ANR in either run. The emulator was restored: the
26eabe0 debug APK, `keystore2` running, `adb unroot`,
`adb reverse tcp:8080 tcp:8080`.

For the next APK batch:

1. `adb root`, then `adb shell pidof keystore2` (the pid)
2. `adb shell am force-stop dev.keepclone.keepclone`, `adb logcat -c`
3. `adb shell kill -STOP <pid>`
4. `adb shell am start -n dev.keepclone.keepclone/.MainActivity`
5. ~8 s later: spinner, "Starting…", "The phone's keystore is slow to
   answer. Still trying…"; ~22 s after launch: "The phone's keystore
   did not answer. Try again." and Try again
6. `adb shell kill -CONT <pid>`, press Try again: the phase's screen
7. `adb logcat -d -s flutter` shows three `WARNING PhaseRoute: a start
   was refused` lines
8. Second run: repeat 2-4, thaw after the first WARNING line: the
   phase's screen with no press, one WARNING line
9. `adb logcat -d -b events -s am_anr`: nothing new
10. `adb unroot`, then `adb reverse tcp:8080 tcp:8080` again (unroot
    restarts adbd and drops it)

## Documentation

Updated as listed. `auth.md` is untouched (Boundaries), although its
phase diagram still says "a probe, until F112's list" for the open
phase — that probe is not this one, and the line is stale on its own.
The toolbox's emulator row mentioning "the probe `mobile/lib/main.dart`
draws" is D034's.

## Findings to file

0. `_attempt`'s `on Object` wraps the phase's `setState` too, so an
   error from drawing (a setState after dispose, in round 1's
   mutation) is logged and classified as a refused start. The guard
   holds today; moving the setState out of the try would make a
   drawing error not pass for a refusal. Not done: round 1 was tests
   and docs only.

1. `mobile/lib/sync/sync_presence.dart:81` says a core that will not
   answer "is what the route's own probe says"; the route no longer
   has a probe, and mid-session the start screen does not draw at all
   (only before a phase). A doc-comment fix outside this task's files.
2. `mobile/doc/architecture/auth.md:22` names "a probe, until F112's
   list" for `Phase_Open`, which draws the notes list today.

## Follow-up

- The split way off the device (a database that will not open) is the
  v2.1 task the plan names; `noCore` here has its sentence only.
- Maintainer's veto at accept on the defaults: two retries at 1 s and
  3 s, one start per Try again, the sentences.

## Device check

The steps above, run again on the dcb097b batch.

```yaml
date:    2026-09-27
by:      the lead's agent
build:   a debug build of main at dcb097b, APK sha256
         49ddb8285e58a70e77deacd39daff07c54d334b9d2cbab5806b97138aeb924b1
device:  emulator-5554
frames:  {keepclone}/screenshots/dcb097b
```

- **Steps 1-5, keystore2 frozen, a cold start: PASS.** At +8 s
  "Starting…" and "The phone's keystore is slow to answer. Still
  trying…"; at about 24 s "The phone's keystore did not answer. Try
  again." and the button.
  Frames: `B048-5-still-trying.png`, `B048-5-try-again.png`.
- **Step 6, thaw and Try again: PASS.** The list (the phase's screen).
  Frame: `B048-6-after-try-again.png`.
- **Step 7, logcat: PASS.** Three `WARNING PhaseRoute: a start was
  refused` lines, at +9, +15 and +23 s after launch. No frame.
- **Step 8, thaw after the first WARNING: PASS.** The list with no
  press, one WARNING line. Frame: `B048-8-thawed-no-press.png`.
- **Step 9, ANR: PASS.** `am_anr` empty. No frame.
- **Step 10, restore: done.** keystore2 running (S), `adb unroot`, the
  reverse back. No frame.
