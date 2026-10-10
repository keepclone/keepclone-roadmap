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
mobile/lib/auth/opening_screen.dart (main f7f7c30f):
  75-86    _signOut: calls core.signOut() directly; no question, no
           sentence about what is lost
  115-118  the Sign out button, shown under any failure to open
mobile/lib/auth/account_screen.dart:171-213
  the other way out: confirmStep with "Every note on this device is
  removed. ... Changes that have not reached the server yet are
  lost." and "Sign out and delete"
mobile/doc/architecture/auth.md:
  387-390  Sign out succeeds offline; the core removes the entries and
           empties the tables
  403      Open fails part-way: the reason, Try again, Sign out
```

A failure to open is exactly when edits may be waiting: the device
could not sync while the account was closed, and a failure that clears
on `Try again` loses nothing, while `Sign out` loses them for good.

Google Keep warns before this loss: removing the Google account from an
Android phone asks first and says the account's data leaves the phone,
and Keep on the web asks before a tab with unsaved changes closes.

Related, not the same:

- `B040` — recovering when opening fails once. Today Sign out on the
  opening screen always fails after a refused `Open` (the session holds
  no database); B040 makes it work, so B040 depends on this task, or
  Sign out would throw away unsent edits with no question in between.
- `B176` — a database that will not open at all has no session to sign
  out of; its own way off asks for a confirmation.
- `B204` — says how many changes would be lost, and only when some
  are. It owns every count and every condition in the question; this
  task asks the account screen's question, unchanged, from one more
  place.

Settled in preparation (`30-plan.md`, "Open to veto"):

- Both ways out ask one shared question, with the account screen's
  words.
- The opening screen always warns. It cannot read what waits: with the
  account not open, the core refuses every read but `Open`, `SignOut`,
  `Start`, `Phase` and `ServerInfo` (`AccountNotOpen`).

# Goal

Signing out from the opening screen says what it throws away and asks
before doing it, as signing out from the account screen does.

# Acceptance Criteria

- Tapping `Sign out` on the opening screen asks first, with the same
  question the account screen asks: every note on this device is
  removed, and changes not on the server yet are lost.
- Two quick taps on `Sign out` ask once.
- Cancelled, nothing is signed out, and the screen still shows the
  reason it could not open, `Try again` and `Sign out`.
- Confirmed, the device signs out as today.
- Signing out from the account screen asks and behaves as before.

# Evidence

- `mobile/lib/auth/opening_screen.dart:75-86, 115-118` at f7f7c30f
- `mobile/lib/auth/account_screen.dart:171-213`
- `mobile/doc/architecture/auth.md:387-390, 403`
- `core/crates/keepclone-core/src/application/session.rs`,
  `out_of_phase`: what the core answers while the account is not open
