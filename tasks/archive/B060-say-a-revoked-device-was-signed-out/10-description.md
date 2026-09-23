# Tell a revoked device why it is back on the connect screen

# Abstract

A device revoked from another one drops to the connect screen with no
sentence saying why, so the person cannot tell a revoke from a crash or
a lost account.

# Context

On a second phone, open Account → Devices and revoke the first. The
first phone, next time it syncs, is on the connect screen, empty, with
nothing said (`F111`'s device check 6). The old client reconciled a
device the server signed out (`F012`); Keep tells a person their
account was removed from the device.

The shell cannot tell this drop from its own sign-out today — that is
`F131`'s answer.

# Goal

A person whose device was signed out by the server is told so on the
connect screen, and what to do to come back.

# Acceptance Criteria

- The connect screen, reached by a server-side sign-out, says in one
  sentence that this device was signed out and how to join again.
- Reached by the person's own sign-out, or on a fresh install, it says
  nothing of the kind.
- A widget test for each, over `FakeCoreClient`.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F111`'s `50-result.md`, by-hand check 6 (Galaxy S23)
- `F012` — the old client's reconcile
- `mobile/lib/auth/connect_screen.dart`
