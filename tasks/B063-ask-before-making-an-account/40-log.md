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

