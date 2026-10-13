# Keep the opening screen's words and button still when what it says changes

# Abstract

The two screens a launch passes before the notes — the start screen
("Starting…") and the opening screen ("Opening your account…") — centre
their contents. So each change in what they say (the line that the
phone's keystore is slow, a stop's sentence and its buttons, Try again)
re-centres them and moves the spinner, the words and the buttons.
B063 stopped the same jump on the connect screen by hanging its column
from the top; these two are the screens still built the old way.

# Context

Found in `B063`'s preparation, 2026-09-27 (its plan, Open to veto V1):
on the connect screen, when `Test connection` answered, the join form
appeared under the address field and the centred column re-centred —
the address field went from y 1182 to y 768 on the emulator. `B063`
hangs that screen's column from the top
(`SafeArea > SingleChildScrollView(24) > Align(topCenter) >
ConstrainedBox(420)`) and named only it.

```yaml
the same shape, at d7080225:
  mobile/lib/start_screen.dart     StartScreen.build: Scaffold > SafeArea >
                                   Center > SingleChildScrollView(24)
  mobile/lib/auth/opening_screen.dart
                                   build: Scaffold > Center > Padding(24)
                                   > Column; no SafeArea, no scroll view.
                                   The first grep (Center over a scroll
                                   view) missed it for that reason
what the start screen says (B048, B049):
  starting:  spinner, "Starting…"
  slow:      the same, and "The phone's keystore is slow to answer.
             Still trying…" under it
  stopped:   one sentence; Try again for keystoreSilent,
             keystoreRefused and other; no button for B049's
             schemaAhead, deviceFull, journalModeRefused, nor noCore
  Try again: back to starting (no slow line), then the phase or a stop
what the opening screen says (B040, B205):
  opening:   "Opening your account…" (no spinner)
  slow:      the same, and the keystore line under it
  stopped:   the refusal's sentence, Try again, and Sign out under it
  Try again: back to opening, then the notes or a stop
  Sign out:  asks first (B205); a failed sign-out replaces the sentence
             with "Signing out did not finish. Try again." and keeps
             both buttons
```

Each change alters the column's height, so the first line moves by
half the difference: up when the slow line appears, and to a new place
again when the stop replaces it. Nothing here has a field or a
keyboard, and a control never lands where a different control was drawn
a moment earlier except on the opening screen, where Sign out sits
under Try again and asks first. So the cost is a visible jump on a
screen a person is waiting on, not a wrong action. `B048`'s first device
launch after a reinstall sat about 20 s on the slow line; nobody noted
a jump.

Google Keep draws no screen of words while it starts: Android's launch
screen (the app's icon, centred) and then the notes. It has no
equivalent of a stopped start to compare.

Decided (by default, open to veto in the plan):

- **Act**, and give both screens the connect screen's shape, so every
  full-screen state before the notes hangs from the top: one shape, and
  the first line stays at one place through every change.
- **Both screens**, not only the start screen: a launch goes from one to
  the other, and the opening screen changes the same way.
- A button whose sentence changes length while it stays on screen (only
  the opening screen's failed sign-out) moves by the difference; that
  is accepted, since the one control that can come under a tap meant
  for Try again is Sign out, which asks first.

# Goal

On the start and opening screens, the first line — the spinner, or
"Opening your account…" — and a stop's sentence and buttons stay where
they are drawn when what the screen says changes.

# Acceptance Criteria

- On the start screen the spinner and "Starting…" do not move when the
  slow line appears; a stop's sentence starts where the spinner started;
  after Try again the spinner is back at that place, and the same stop
  again draws its sentence and Try again where they were.
- On the opening screen the same holds for "Opening your account…", the
  slow line, and a refusal with Try again and Sign out.
- Both screens have the connect screen's shape, and `mobile/doc` says
  in one place why the screens before the notes hang from the top.
- No sentence, button, or what a button sends changes.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `B063`'s `30-plan.md`, Open to veto V1 (the 1182 -> 768 jump),
  2026-09-27
- `mobile/lib/start_screen.dart` `StartScreen.build`, `_Starting`,
  `_Stopped`, and `mobile/lib/auth/opening_screen.dart` `build`,
  `_Opening`, at d7080225
