# Result — B205

## Commit

Committed on `fix/B205-warn-before-sign-out-on-opening-screen` as
`05dd3b8f (accepted as 02de26ec, the lead's rebase onto de64d9a1, no conflict; analyze, format, the suite (2205 passed) and cairn arch check run again by the lead)`, on top of `be168c67`:

```text
fix(auth): ask before signing out from a screen that could not open

When the account failed to open, Sign out on the opening screen
signed the device out at once. The core then empties this device's
notes, so changes that had not reached the server were lost without
a word, at the very moment they were most likely to be waiting.

Both ways out now ask one question, confirmSignOut, with the account
screen's words unchanged. The opening screen always asks: the core
answers no read while the account is not open, so it cannot tell
whether anything waits. A flag set before the question is built
stops a second press in the same frame, which the navigator stops
for a pointer but not for TalkBack. A no keeps the reason and both
buttons.

Closes B205
```

Steps the lead took over: `roady task start`, `roady task review`
and the store commit. This session committed in keepclone with the
permission the lead passed on.

## Summary

`Sign out` on the opening screen now asks the account screen's
question before anything is sent. The question lives once, in
`confirmSignOut`, and both screens ask it. The three veto rows of the
plan were followed as written: one shared question with unchanged
words; the opening screen always asks; nothing new is said after a
confirmed sign-out.

## Acceptance Criteria

Every test below was run against the base `opening_screen.dart`
(`f7f7c30f`, put back with `git checkout f7f7c30f -- <file>`): all
four new claims failed there ("names what it costs": 0 widgets with
the sentence; cancelled / confirmed: no `Cancel` / no
`Sign out and delete` to tap; two quick taps: 0 questions).

| Criterion | Evidence | Result |
|---|---|---|
| Sign out on the opening screen asks first, with the account screen's question | `opening_screen_test.dart` "names what it costs before it happens": the sentence "Changes that have not reached the server yet are lost." and `Sign out and delete` are shown, and no `SignOut` was sent. The words are the account screen's by construction: both call `confirmSignOut` | pass |
| Two quick taps ask once | "two quick taps ask once" (two pointer taps before a frame: one question) and "a second press in the same frame from TalkBack asks once". With the `_busy` guard removed, the TalkBack test found 2 questions; the pointer test still passed, because the navigator absorbs pointers in the frame of a push (40-log.md) | pass |
| Cancelled, nothing signed out; reason, Try again and Sign out shown | "cancelled, signs nothing out and keeps both ways out": no `SignOut` in the commands, the reason shown, both buttons `enabled`. Routing the no through `_stopWith(null)` made it fail (0 widgets with the reason) | pass |
| Confirmed, signs out as today | "confirmed, takes the device off once": exactly one `Command_SignOut`, and it is the last command; the reason is gone as before | pass |
| The account screen asks and behaves as before | `account_screen_test.dart` "signing out" group (3 tests) and `phase_route_test.dart` "signing out from the account screen lands on the connect screen, and says so", all unchanged, pass | pass |

## Changes

```yaml
mobile/lib/auth/widgets/confirm_sign_out.dart:
  new. confirmSignOut(context): the account screen's question, words
  unchanged, over confirmStep
mobile/lib/auth/account_screen.dart:
  _signOut calls confirmSignOut where it called confirmStep; one import
mobile/lib/auth/opening_screen.dart:
  _signOut: returns if _busy, sets _busy, asks, re-checks mounted; a
  no turns _busy off and keeps the reason; a yes runs the old body.
  Its doc comment says why. One import line (the only change outside
  _signOut)
mobile/test/auth/opening_screen_test.dart:
  the old "signing out from a failed open" test becomes a group of
  five: the question, cancel, confirm, two pointer taps, a TalkBack
  press in the same frame
mobile/doc/architecture/auth.md:
  the "Open fails part-way" row says Sign out asks first, and always;
  "One pop, ever" says both sign-outs take the same shape, a `_busy`
  flag set before the question is built, and why a pointer is not the
  case it is for, and its trap block names both screens; "Making an account asks first" lists the opening screen
  among those asking through confirmStep
mobile/doc/slices/auth/auth.md:
  the widgets/ line names the sign-out question both ways out ask
```

## Tests

```yaml
fvm flutter analyze:  No issues found
fvm dart format .:    250 files, 0 changed
fvm flutter test:     All tests passed, +2198 (at 05dd3b8f)
cairn arch check:     no findings
```

No device step, as the plan says: until `B040` lands, `Sign out` after
a refused `Open` fails on a device.

Frames of the question over the opening screen after a refused open
(`Failure.keysUnusable`), 1080x2400 at 2.625, Roboto loaded:

```text
<store>/tasks/B205-warn-before-sign-out-on-opening-screen/artifacts-05dd3b8f/
  opening-sign-out-light.png
  opening-sign-out-dark.png
  opening-sign-out-font-scale-2.png   the words scroll, the two buttons
                                      stay below, as confirmStep does
```

To make them again: a throwaway `mobile/test/auth/b205_frames_test.dart`
pumps `RepaintBoundary > MaterialApp(theme: AppTheme.light, darkTheme:
AppTheme.dark, themeMode)` around `OpeningScreen` over a
`FakeCoreClient` that refuses `Open`, loads Roboto as
`largest_font_sideways_test.dart` does, sets
`textScaleFactorTestValue` to 1 or 2, taps `Sign out`, settles, and
writes `boundary.toImage(pixelRatio: 2.625)` as PNG to the directory
passed in `--dart-define=B205_OUT=<dir>`. It was deleted after the run.
The frames were drawn at `08c7fcf7`; the rebase onto `be168c67` met
none of the drawn files, so they show `05dd3b8f` too.

## Documentation

Updated: the two pages above. Left alone: the phases diagram in
`auth.md` ("refused -> the reason, Try again, Sign out") still holds;
the "Sign out: succeeds offline" line already says the dialog warns.

## Follow-up

None filed.

## Noticed

- The account screen's "two taps ask once" test stays green with that
  screen's `_busy` guard removed (the reviewer's mutation): the
  navigator already stops a second pointer. The TalkBack test this
  task added, written for the account screen, would catch it. `B204`
  owns that screen's sign-out next.
