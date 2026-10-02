# Keep the opening screen's words and button still when what it says changes

# Abstract

The start screen centres its contents, so each change in what it says
(Starting…, the line that the phone's keystore is slow, a stop's
sentence and its Try again) re-centres them and moves the spinner, the
words and the button. B063 stops the same jump on the connect screen,
and the start screen is the one other screen built this way.

# Context

Found in `B063`'s preparation, 2026-09-27 (its plan, Open to veto V1):
on the connect screen, when `Test connection` answered, the join form
appeared under the address field and the centred column re-centred —
the address field went from y 1182 to y 768 on the emulator, possibly
with the keyboard still up. `B063` top-anchors that screen
(`Align(topCenter)` in place of `Center`) and names only it.

```yaml
the same shape, at ff4cfbc8 (grep of Center( over SingleChildScrollView
in mobile/lib):
  mobile/lib/auth/connect_screen.dart:232  - B063's, being fixed
  mobile/lib/start_screen.dart:98          - Scaffold > SafeArea >
                                             Center > SingleChildScrollView
what changes on the start screen (B048):
  _Starting:  spinner, "Starting…", and after a slow start the line
              "The phone's keystore is slow to answer. Still trying…"
  _Stopped:   the stop's sentence, and Try again when offered
  Try again:  back to _Starting, and possibly _Stopped again
```

Each of those changes the column's height, so the column moves by half
the difference. What is different from the connect screen: there is no
field and no keyboard, and at most one control, so a tap cannot land on
a different control than the one drawn — the cost read from the code is
a visible jump, not a wrong action. A Try again pressed twice quickly
lands on whatever the re-centred `_Starting` column has there, which is
no control.

`B048`'s first device launch after a reinstall (2026-09-27) sat about
20 s on the slow line before the start answered; that is the one
observed moment this screen changed under a person, and nobody noted a
jump.

## Open questions

- **Whether to act.** Keep's own start is a splash with nothing to
  tap; the question is only whether the move is worth removing. The
  default is to anchor the column the way `B063` anchors the connect
  screen, for one shape across the app's full-screen states, which is
  cheap; the alternative is to close this as a look that found nothing
  that costs a person.
- Whether anchoring to the top reads worse for a spinner alone than a
  centred one (a device frame of each decides it).

# Goal

The start screen's contents stay where they are when what it says
changes, or the task records that the move costs nothing.

# Acceptance Criteria

- Either the start screen no longer re-centres when the slow line, a
  stop or Try again changes its contents (a widget test comparing the
  first line's position before and after), or the task is closed with
  the device frames that show the move is harmless.
- The shape matches the connect screen's after `B063`, or the reason it
  differs is said in `mobile/doc/architecture/`.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `B063`'s `30-plan.md`, Open to veto V1 (the 1182 -> 768 jump),
  2026-09-27
- `mobile/lib/start_screen.dart:95-105` and `_Starting` / `_Stopped`,
  at ff4cfbc8
