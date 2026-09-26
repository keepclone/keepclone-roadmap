# B048 — plan

## For the lead: no fork, a veto list

```yaml
1_split: the way off the device (a database that will not open, a
  "clear this device" flow) leaves B048 for a new v2.1 task after
  B049; B048 keeps the retry and the sentences. File it before ready.
2_retries: the shell sends Command.start again on its own twice, after
  1 s and after 3 s, for secureStoreUnavailable only; then Try again,
  which sends ONE start per press (a person who waited ~20 s should
  not press into another 20 s of spinner)
3_screen_meanwhile: spinner + "Starting…"; once a start has failed,
  a second line "The phone's keystore is slow to answer. Still
  trying…"
4_sentences: the table under Implementation Strategy
5_no_reorder: the theme read stays first (why under Analysis)
6_no_core_change: every refusal the screen needs exists
  (Failure::SecureStoreUnavailable / SecureStoreRefused,
  CoreUnavailableKind); none is missing
```

## Analysis

```yaml
mobile/lib/main.dart:
  43-58: main awaits ThemeChoice.read (1 s) beside the support dir,
    then BridgeCoreClient.starting, then runApp
  118-134: _settle - startSession(), phase(); CoreUnavailable becomes
    '${kind.name}: $message', anything else (CoreRefused included) is
    kept as the object; both land in _refusal, never cleared
  178-183, 218-233: _refusal draws _Probe('the core did not start:
    $refusal') - the thrown value rendered, which auth.md's rule
    ("the thrown value is never rendered") forbids everywhere else;
    null phase draws _Probe('starting')
refusal classes at start:
  CoreRefused(Failure.secureStoreUnavailable): the adapter's 5 s
    timeout (or no plugin); transient - a second Start re-reads
    (session.rs settle, Held::Closed kept on refusal)
  CoreRefused(Failure.secureStoreRefused): the store answered with an
    error (a PlatformException code); a retry is cheap, rarely cures it
  CoreRefused(other) / CoreAnsweredOtherwise: a defect
  CoreUnavailable(any kind): no actor - a database or runtime that
    would not open (the stale database reads notStarted until B049),
    or a dead thread (B047). Command.start cannot cure it; only a new
    bindings.start could, over a new BridgeCoreClient
serialisation (question 3): >-
  flutter_secure_storage 11.2.0 serves every call on one HandlerThread,
  and the process's first call runs initialize(), which loads the
  cipher from the Android keystore - that is where a slow keystore
  costs. The theme read is that first call. Reordering moves the cost,
  it does not remove it: with the core first, the theme read would
  queue behind two core reads, time out at 1 s and paint system on
  every slow start, to give the core back at most the 1 s the theme
  held. Keep the order; the retry is what absorbs the residue, since a
  second Start's reads land on a worker that has drained.
old client: frontend awaited FlutterSecureStorage.read with no timeout
  (frontend/lib/auth/data/session_store.dart:45-54) - an unbounded
  wait; the adapter's bound stays (its "never hangs" contract).
```

## Implementation Strategy

`_PhaseRouteState` owns the attempt loop; a new `lib/start_screen.dart`
(app slice: `mobile/lib/*.dart`) draws it and owns the sentences. Local
state in the route's `State`; no cubit (one flow, one widget).

```yaml
attempt: send startSession(); on success phase() and route as today
auto_retry: only a CoreRefused carrying secureStoreUnavailable; at most
  two more attempts, pausing 1 s then 3 s; a pause ends early on
  dispose and nothing is sent after it
try_again: clears the refusal, shows "Starting…", one attempt
logging: each failed attempt logs once at WARNING through a Logger
  named after the route: the refusal's toString (a Failure's case and
  the platform's message, never a stored value - core.md's trap)
screen: no AppBar-only probe any more; the starting state and the
  refused state are the start screen's; the phase screens are untouched
```

| refusal at start | sentence | auto-retry | Try again |
|---|---|---|---|
| `secureStoreUnavailable` | The phone's keystore did not answer. Try again. | 2 | yes |
| `secureStoreRefused` | The phone's keystore would not hand over keepclone's keys. Try again. | no | yes |
| `CoreUnavailable`, any kind | keepclone could not open its notes on this phone. | no | no |
| any other refusal or throw | keepclone did not start. Try again. | no | yes |

Rejected on the way:

```yaml
a longer adapter timeout: holds the core's thread longer on every
  call, mid-enrolment too; the retry costs nothing there
retry inside the core's Start: Start is "the one secret-store read per
  launch"; a retry policy is the shell's, and no core change is needed
Try again re-running bindings.start: needs a new CoreClient under the
  whole tree, and cures neither case it reaches (a stale database
  fails again; a dead actor is B047's)
theme read after the core's: see serialisation
```

## Files to Modify

```yaml
mobile/lib/main.dart: the attempt loop in _PhaseRouteState; _Probe
  and the rendered refusal go; build draws the start screen while
  there is no phase
mobile/lib/start_screen.dart (new): the starting and refused states,
  the sentence per refusal, the Try again callback
mobile/test/phase_route_test.dart: the tests below, over
  FakeCoreClient refusing Command.start with Reply.refused like the
  core does
mobile/doc/slices/app/app.md: the file table; "Routing is on the
  phase" (the probe sentence is no longer true); a new section on the
  start's retries, with a trap block binding mobile/lib/main.dart and
  mobile/lib/start_screen.dart: the theme read Dart gave up on still
  holds the plugin's one worker, so the core's first read waits
  behind it
mobile/doc/architecture/settings.md: in "It is read before runApp",
  one sentence that the 1 s is Dart's give-up, not the call's, and a
  link to that section
mobile/doc/architecture.md: the shape tree gains start_screen.dart
```

## Task Checklist

1. Baseline: `fvm flutter analyze` and `fvm flutter test` from
   `mobile/`, recorded in the log.
2. The start screen and its sentence table, as pure presentation.
3. The attempt loop in `_PhaseRouteState`; `_Probe` removed.
4. Tests (claims, not recipes):
   - a start refused `secureStoreUnavailable` every time ends on the
     keystore sentence and Try again, after exactly three starts
   - a start refused once and then started reaches the phase's screen
     with no press
   - Try again after the retries, against a core that now starts,
     reaches the phase's screen and the sentence is gone
   - while a pause runs, "Starting…" and the second line are shown
   - `secureStoreRefused` shows its sentence and Try again after one
     start, with no automatic second one
   - a `CoreUnavailable` at start shows its sentence, no Try again,
     and one start only
   - no refused state renders the thrown value or its message
   - a route disposed during a pause sends nothing afterwards and
     leaves no timer pending
5. Docs as listed; `cairn context mobile/lib/start_screen.dart` names
   the new trap.
6. The emulator step (below) on the next APK batch; verdict in the log.
7. The gate.

### The emulator step

A deterministic slow keystore on a `google_apis` emulator image, which
allows `adb root`: freeze the keystore daemon, cold-start the app, and
thaw it.

```sh
adb root
adb shell am force-stop dev.keepclone.keepclone
adb shell pidof keystore2                       # <pid>
adb shell kill -STOP <pid>
adb shell am start -n dev.keepclone.keepclone/.MainActivity
# ~25 s later: the keystore sentence and Try again
adb exec-out screencap -p > /tmp/b048-refused.png
adb shell kill -CONT <pid>
# press Try again: the phase's screen
adb logcat -d -v brief -s flutter | grep -i refus   # one line per attempt
adb unroot
```

Second run: thaw during the "Still trying…" line; the app reaches the
phase with no press. The step is untried: a cold start cannot have
the cipher cached, so a frozen `keystore2` should stall the plugin's
first call, but the daemon's name or the image may differ. If it does
not stall, record that and rely on the tests; F148's host-load
reproduction is too unreliable to be a check. Whether an ANR recurs
is recorded, not fixed here.

## Boundaries

```yaml
core/: untouched - no refusal variant is missing
mobile/lib/core/secure_store_adapter.dart: untouched - its 5 s bound
  and "never throws, never hangs" contract stay
mobile/lib/settings/theme_mode_store.dart, main()'s theme read: order
  and 1 s timeout unchanged (serialisation, above)
B047 / T052: nothing about the actor slot, a dead thread or its lock;
  CoreUnavailable gets a sentence and no action
the way off the device: no sign-out, wipe or file removal here - the
  split task's
the sign-in flow: ConnectScreen, OpeningScreen and auth.md's refusal
  table untouched; the phase screens draw exactly as today once a
  start has succeeded
PhaseRoute's order: the events listener still goes on before the
  first Command.start (app.md), and a retry adds no second listener
FakeCoreClient: no new member - its answering closure can refuse and
  then start
```

## Definition of done

```sh
cd mobile && fvm dart format .                    # changes nothing
cd mobile && fvm flutter analyze                  # no issues
cd mobile && fvm flutter test                     # all green
cd mobile && fvm flutter test test/phase_route_test.dart   # green
cairn arch check                                  # clean
grep -rn "the core did not start" mobile/lib      # nothing
grep -n "_Probe" mobile/lib/main.dart             # nothing
grep -n "keystore did not answer. Try again" mobile/lib/start_screen.dart   # one line
git diff --stat main -- core mobile/lib/core mobile/lib/auth   # empty
cairn context mobile/lib/start_screen.dart        # names the new trap
```

## Risks

```yaml
a pending timer at the end of a widget test: flutter_test fails the
  test; the dispose claim covers it
a retry landing after the phase arrived by event: a Started after a
  PhaseChanged must not route backwards - the route follows the phase
  whichever arrives first
ANR unexplained: the step records whether it recurs; if it does with
  the UI idle, it is a finding for a task of its own
secureStoreRefused unrecoverable (a keystore that lost its key): Try
  again loops honestly; the way off is the split task's
```
