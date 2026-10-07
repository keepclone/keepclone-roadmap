# Make the toolbox's emulator check describe the app's real screens

# Abstract

The toolbox's entry for running the app on the emulator against the
release core library has you check a diagnostic screen that asked the
core questions and, after a relaunch, a state reading "enrolled, not
open". Since F111 the app draws its real screens instead (connect, the
notes list, and a start screen while the core starts or fails), so a
maintainer following the entry looks for screens that no longer exist.

# Context

Found in `F117`'s execution (its `50-result.md`, Findings to file, 7:
"Stale since F111; D021's ground"). `D021` was read first: it is about
two other rows on the same page (a debug APK row that does not exist,
and the bindings row's `git -C ../../..` check), and its criteria say
"No other row changes", so this is a task of its own.

```yaml
doc/toolbox.md, at 0607bb0f (845a04b4: 910-958, unchanged):
  1030 '### The shell on the emulator, against the packed release
        library'
  1036-1039 "The probe `mobile/lib/main.dart` draws is what asks them -
        the phase on launch, `ServerInfo`, an account made and adopted,
        and the account opened"
  1041-1045 "force-stop the app, launch it again, and the phase has to
        settle at `enrolled, not open`, which it can only do if
        SecureStoreAdapter read both entries"
  the sh block: ... adb exec-out screencap -p > /tmp/phase.png ...
mobile/lib/main.dart, at 0607bb0f:
  57 runApp(KeepcloneApp(...)); 84 home: PhaseRoute
  95-212 PhaseRoute: the phase decides the connect screen, the
        enrolment, or NotesListScreen
  214-230 _Probe: "What the route draws when there is no screen to
        draw: the core starting, and the core that would not start."
```

The row's three claims still stand as questions (the packed release
library answers; the keystore round trip survives a relaunch; a stale
library stops the app on the content hash); what changed is what the
screen shows when they hold.

Decided (preparation, 2026-10-07, at 484bc7cb, open to the lead's
veto):

- A relaunch with both secrets back passes the start screen and the
  opening screen by itself (`OpeningScreen` opens the account on
  arrival, `mobile/lib/auth/opening_screen.dart:7-13`) and lands on
  the notes list of the account made before the force-stop. A lost
  secret lands elsewhere: the start screen's keystore sentence or the
  connect screen. The row names the screens the run shows.
- The row stays separate and keeps all three claims. The golden path
  force-stops and relaunches too (`step_restart`), but only on a debug
  build, which it needs for `run-as`. A release build is the only one
  R8 shrinks (`mobile/doc/architecture/android-build.md`, "A Flutter
  release build turns R8 on"), so the keystore round trip on a release
  build has no other check. The row says the golden path covers the
  same relaunch on a debug build.

# Goal

The emulator row describes the shell `main.dart` draws, and each of
its checks names what the screen shows when it passes.

# Acceptance Criteria

- The row names no probe, `ServerInfo` screen or `enrolled, not open`
  phase; it says what a person sees on a first launch, after making an
  account, and after a force-stop and relaunch.
- The content-hash check and the release library's claim are kept.
- The overlap with the golden-path row is settled one way or the
  other, and the result says which.
- No other row changes (`D021` has its own).

# Evidence

- `F117`'s `50-result.md`, Findings to file, 7
- `doc/toolbox.md:1030-1072` (0607bb0f)
- `mobile/lib/main.dart:57-230`
- `D021`: the same page, other rows
