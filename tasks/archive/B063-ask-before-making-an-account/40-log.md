# Log: B063

Branch `fix/B063-ask-before-making-an-account`, cut from main ff4cfbc8.
The veto table V1-V5 was taken as written (every default).

## Baseline

At ff4cfbc8: `fvm flutter analyze` — No issues found; `fvm flutter
test` — 1635 passed, none failed. The baseline suite was started in the
background and overlapped the first edits (the `_confirm` move in the
account and devices screens); it added no test and changed no words, so
the count stands as the base's.

## Notes

- The plan's test "two taps on the create control before a frame open
  one question" cannot be written with two `tester.tap` calls: the
  second tap already hit-tests the dialog's barrier, so it passes with
  or without the guard. The test calls the button's `onPressed` twice
  with no frame between, which is the case the guard exists for; with
  the `_asking` check removed it fails (checked by hand, then restored).
- The plan's Risk "the flag outlives a gone screen": the test replaces
  the connect screen's route under the open question
  (`navigator.replace`) and answers yes; nothing is sent. A first try
  with `pushReplacement` replaced the dialog instead, being the top
  route.
- The fake's `RegistrationClosed` refusal has no test of its own: the
  screen offers no create control when registration is closed, so no
  screen test can reach it, and a test of the fake is not a test of the
  screen.
- `golden_path_check.py` also closes the keyboard before the create
  tap: the anchored column leaves the create control under a docked
  keyboard, where it is covered rather than moved.
- Red at the base: with ff4cfbc8's `connect_screen.dart` in place, 13
  tests of `connect_screen_test.dart` fail (the nine new ones and the
  four existing create tests, which now answer the question); the
  keyboard and recovery-field tests fail on position and focus, not on
  a missing finder.
- The plan's gate line `grep -rn "Future<bool> _confirm" mobile/lib/auth/`
  matched the first name of the connect screen's asking method
  (`_confirmANewAccount`); it is `_askForANewAccount`, so the line
  returns nothing as written.
- Device step: after Cancel the dialog hands focus back to the field
  that had it, so the keyboard comes back over the create control;
  recorded as a finding in the result, not changed.
- The plan's device-step landscape check (Risks) was not walked.
- Emulator restored: dcb097b APK, `pm clear`, rejoined the golden-path
  account through the old connect screen, `adb reverse` in place,
  `show_ime_with_hard_keyboard` 0.

Branch tip: f9e7ba4691d62d2ec960cb8717f75a82ed3143f9.

## Review round 1 (on f9e7ba46)

Fresh reviewer, read-only, detached at f9e7ba46. Gate re-run: `fvm dart
format .` 0 changed; `fvm flutter analyze` No issues found; `fvm
flutter test` 1644 passed.

### The state machine, re-derived

```text
SC  _createAccount (connect_screen.dart:156-185)

idle --tap--> [_asking?] --yes--> return (no question, nothing sent)
                 | no
                 v
          _asking = true; await confirmStep
                 |
     no / barrier / back          yes
          |                        |
   finally _asking=false    finally _asking=false
   return, fields kept             |
                           [mounted?] --no--> return, nothing sent
                                   | yes
                           _joining: _busy=true (setState, same
                           microtask chain as the pop: no pointer
                           event can land between yes and busy)
                                   |
                           CreateAccount --refused--> _refused: fields
                                   |                  kept, create control
                                   |                  back, _asking false
                           _keyOfTheNewAccount = key
                           Enrol --refused--> "account was made",
                                   |          key held, create hidden,
                                   |          "Join the account just
                                   |          created" -> Enrol alone
                           key = null; PhaseChanged unmounts the screen
```

- Two `CreateAccount`: not reachable. Same-frame taps: `_asking`.
  After the yes: `_busy` is set before the next event is dispatched,
  and the barrier's `IgnorePointer` flips on the same frame that
  rebuilds the control disabled, so there is no frame where the
  control is live and the barrier is not absorbing. After a refused
  Enrol: the control is gone while the key is held. The real core
  would not refuse a second in-flight `CreateAccount` (`serve` takes
  `&mut self`, so it queues it and makes a second account); the shell
  guards are the only guard, and the fake answering `accountCreated`
  every time matches that.
- None sent when one should be: only if `_asking` stuck at true; the
  `finally` prevents it, but no test pins it (M8 below).
- A yes outliving the screen: `!mounted` after the await stops it.
  The real phase move swaps `ConnectScreen` for another widget inside
  the same route (`main.dart` build switch), so the question stays
  drawn over the next phase's screen and its yes finds the State
  unmounted. `navigator.replace` of the screen's route leaves the
  dialog up and unmounts the State the same way: a fair stand-in on
  the axis that matters. On the connect screen nothing can move the
  phase while the question is up, so the lingering dialog is
  theoretical.
- `RegistrationClosed`: the control is not offered; if the server
  closed registration after `Test connection`, the core relays 403 as
  `RegistrationClosed`, `_refused` says "This server does not create
  accounts…" and keeps the fields. No test reaches that path (M7).

### Mutations

| # | mutation | caught by |
|---|---|---|
| M1 | drop `_asking ||` | "two taps before a frame ask once, and yes makes one account" |
| M2 | Cancel pops `true` | "Cancel sends nothing and keeps every field as typed"; account screen "cancelling the repair sends nothing" |
| M3 | `said ?? true` (barrier/back answer yes) | "tapping outside the question sends nothing", "going back from the question sends nothing" |
| M4 | `CreateAccount` sent before the question | six tests of the new group, "one tap asks, and sends nothing while the question is up" first |
| M5 | drop `!mounted` after the question | "a yes that lands after the screen has gone sends nothing" (as a `setState() called after dispose()` failure) |
| M6 | `body: Center(` back | "opening the keyboard moves no control" (every control moves 157 dp: heading 181 -> 24) and "a tap where the recovery field was drawn focuses it" |
| M7 | fake accepts `CreateAccount` with registration closed | **nothing** (35/35 green) |
| M8 | `finally` no longer resets `_asking` | **nothing** (150/150 of `test/auth/` green) |

M6's inset: 882 px at 2.625 = 336 dp on a 411x914 dp window, the
keyboard top at 578 dp; the device frames put Gboard's top at about
y 1500 of 2400 (900 px), so the inset is the device's, and the
centred column moves 412 px in the test against 372 px measured.

M7: the fake keys `ServerInfo` and `CreateAccount` on one flag, and a
closed server offers no control, so the refusal branch is unreachable
from any screen state: it is dead code, not fidelity. A fake-level
test would test the fake. What the branch should serve is a real
path: a server that answered "open" and refuses the create.

M8: a stuck `_asking` would make `Create a new account instead` do
nothing, silently, for the life of the screen, after any Cancel or a
refused create. The device step walked Cancel-then-create once; no
widget test does.

### Defects

1. `mobile/test/auth/connect_screen_test.dart:655` — the
   `when !registrationOpen` refusal can never be reached, and no test
   drives a refused `CreateAccount` at all (pre-existing gap the task
   brushed against). Together with M8: nothing pins that a no or a
   refusal leaves the control asking again.

### Doc nits

1. `mobile/doc/architecture/auth.md:167` — "the heading **now** starts
   at the top": narrates the change. "because the heading starts at
   the top".
2. `mobile/doc/architecture/auth.md:181` — "The ladder behind the yes
   is unchanged.": unchanged against what came before; history. Drop
   it, or say what the ladder is (`CreateAccount`, then `Enrol` with
   the minted key; the refusal table below has the rest).

Held: the trap block follows `traps/schema.yml` (claim heading,
`trap:` with `binds:` on the code, prose after) and `cairn context
mobile/lib/auth/connect_screen.dart` hands it out; Dart diff lines all
within 80 columns; the golden path step reads clearly and `named()`
matches whole, so `Create account` cannot hit the trigger.
Boundaries held: exactly the nine planned files; kit files, core, ADRs
and `frontend/` untouched; account and devices screens change only
`_confirm` -> `confirmStep` with the same strings (plus the import);
`scrollable: true` gives the devices questions the account screen's
scrolling and reads the same. The frozen client's features survive:
registration closed offers no control, the minted key survives a
refused join with "Join the account just created", the kit follows
from the open phase.

### Verdict: accept after fixes

1. Doc nits 1 and 2 (`auth.md:167`, `:181`).
2. In `_pump`, replace the dead `when !registrationOpen` branch with a
   `Failure? createAccount` knob like `enrol`'s, and add one test: a
   create the server refuses (`Failure.registrationClosed()`, the
   server closed registration after it answered) says "This server
   does not create accounts…", keeps every field, sends no `Enrol`,
   and a second tap on the create control asks again. Plus, in the
   Cancel test, a second tap after Cancel asks again. Both must go
   red under M8.

### Findings to file

- None beyond the result's two (focus back after Cancel; landscape not
  walked). The landscape risk re-derived on paper: with the keyboard
  over most of a landscape viewport, the one scroll left
  (`showOnScreen` of the tapped field) moves the form up so the
  recovery field's old place is under the keyboard, not under the
  create control; and the question now stands in front of any tap
  that does land there.

## Round 2 (on ed6bec4d)

The review's fixes, folded with `git reset --soft abe4fb75` into one
commit carrying `Closes B063`; abe4fb75 (the refactor) is unchanged
beneath it.

- `auth.md`: "the heading starts at the top" (no "now"); the create
  section says what the ladder is (`CreateAccount`, then `Enrol` with
  the minted key; the refusal table has the rest) instead of calling it
  unchanged.
- `connect_screen_test.dart`: the unreachable `when !registrationOpen`
  refusal in `_pump` is gone; `_pump` takes `Failure? createAccount`
  like `enrol`'s. New test "a create the server refuses says so, and
  asks again" (`RegistrationClosed` after the server answered open):
  the sentence, every field kept, no `Enrol`, a second tap asks again.
  The Cancel test is now "Cancel sends nothing, keeps every field, and
  asks again" and taps a second time.
- M8 (the `finally` no longer resets `_asking`): both of those tests go
  red (connect tests 34 passed, 2 failed), green again once restored.

Gate on ed6bec4d: `fvm dart format .` 0 changed; `fvm flutter analyze`
No issues found; `fvm flutter test` 1645 passed (+1 against round 1's
1644), none failed.

Branch tip: ed6bec4da599e0a21fc3f2115dbe2dd669f47a07.

## Review round 2 (on ed6bec4d)

The same reviewer, detached at ed6bec4d. `git diff f9e7ba46..ed6bec4d`
touches only `auth.md` and `connect_screen_test.dart`; `lib/` is
identical to round 1's.

- Gate: `fvm dart format .` 0 changed; `fvm flutter analyze` No issues
  found; `fvm flutter test` 1645 passed, none failed.
- M8 (the `finally` no longer resets `_asking`): `test/auth/` 149
  passed, 2 failed, and those two were exactly "Cancel sends nothing,
  keeps every field, and asks again" and "a create the server refuses
  says so, and asks again". Restored afterwards.
- M7 is gone as a mutation: the dead branch was removed, and the
  refusal now comes from the `createAccount` option, which the new test
  depends on.
- `auth.md:167-168` ("the heading starts at the top …") and
  `:181-182` ("A yes runs the ladder: `CreateAccount`, then `Enrol` with
  the key it minted; …") carry no narration.

Verdict: **accept**.

