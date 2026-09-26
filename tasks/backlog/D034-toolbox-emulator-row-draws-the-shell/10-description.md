# Make the toolbox's emulator row describe the shell main.dart draws

# Abstract

`doc/toolbox.md`'s row *The shell on the emulator, against the packed
release library* says a probe drawn by `mobile/lib/main.dart` asks the
core its questions (the phase on launch, `ServerInfo`, an account made
and adopted, the account opened), and that after a force-stop the
phase has to settle at `enrolled, not open`. `main.dart` has drawn the
whole shell since `F111`: the connect screen or the notes list, and
since `B048` the start screen (`mobile/lib/start_screen.dart`, no
probe) while the core starts or when it will not. The row's checks
name screens that are gone. The two other stale probe mentions in
`mobile/` are `B177`'s.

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

## Open questions

- What a relaunch shows when both secrets came back: the notes list
  of the account made before the force-stop, rather than
  `enrolled, not open`. The row should name what the person sees.
- Whether the row stays separate from the golden-path row
  (`mobile/tool/golden_path_check.py`, which makes an account and
  force-stops and relaunches too), or is cut to the two claims the
  golden path does not check (the release library, the content hash).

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
