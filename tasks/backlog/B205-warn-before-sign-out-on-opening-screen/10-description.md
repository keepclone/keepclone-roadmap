# Warn before signing out from the opening screen throws away changes not on the server

# Abstract

When the account fails to open, the opening screen offers `Try again`
and `Sign out`. One tap on `Sign out` signs the device out at once, with
no confirmation, and the core empties this device's notes, so edits
that had not reached the server are gone without a word. It loses data,
so it belongs in v2.1, before `B204`, which only adds a count to the
dialog that already warns.

# Context

Found in `D013`'s review, round 1 (2026-10-07).

```yaml
mobile/lib/auth/opening_screen.dart (main 6107205a):
  73-84    _signOut: calls core.signOut() directly; no confirmStep, no
           sentence about what is lost
  113-116  the Sign out button, shown under any failure to open
mobile/doc/architecture/auth.md:
  205-208  Sign out succeeds offline; the core removes the entries and
           empties the tables
  221      Open fails part-way: the reason, Try again, Sign out
mobile/lib/auth/account_screen.dart:171-189
  the other way out: confirmStep with "Every note on this device is
  removed. ... Changes that have not reached the server yet are
  lost." and "Sign out and delete"
```

A failure to open is exactly when edits may be waiting: the device
could not sync while the account was closed, and a failure that clears
on `Try again` loses nothing, while `Sign out` loses them for good.

Related, not the same:

- `B040` — recovering when opening fails once. Today Sign out on the
  opening screen always fails after a refused `Open` (the session holds
  no database); B040 makes it work, so B040 depends on this task, or
  Sign out would throw away unsent edits with no question in between.
- `B176` — a database that will not open at all has no session to sign
  out of; its own way off asks for a confirmation.
- `B204` — the account screen's dialog warns every time and counts
  nothing.

Open questions:

- Whether the confirmation reuses the account screen's wording, so the
  two ways out say the same, or is one shared dialog.
- Whether the opening screen can say whether anything waits: the
  account did not open, so the status may not be readable.

# Goal

Signing out from the opening screen says what it throws away and asks
before doing it, as signing out from the account screen does.

# Acceptance Criteria

- Tapping `Sign out` on the opening screen shows a confirmation that
  says every note on this device is removed and that changes not on
  the server yet are lost.
- Cancelled, nothing is signed out and the screen still offers
  `Try again` and `Sign out`.
- Confirmed, the device signs out as today.
- Widget tests drive both through the fake core.

# Evidence

- `mobile/lib/auth/opening_screen.dart:73-84, 113-116` at 6107205a
- `mobile/doc/architecture/auth.md:205-208, 221`
- `mobile/lib/auth/account_screen.dart:171-189`
