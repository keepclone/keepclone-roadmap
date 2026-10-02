# Close the sync screen when the server signs this device out

# Abstract

When the server signs this device out while the sync screen is open (for
example, the device was removed from another one), the app's home
becomes the connect screen but the sync screen stays on top of it, still
saying "Syncing now" or counting down to a sync that will never run.
Behind it, the screen keeps asking the app's core for the next sync time
every second, and every refusal is silently ignored.

# Context

From the user's side: a phone whose device was revoked on another
device finds out during a pass — plausibly the pass they watched from
the sync screen. The app's home becomes the connect screen, but the
sync screen is still on top of it, still saying "Syncing now" or
counting down to a pass that will never run. Back reveals the connect
screen. Keep has no equivalent state; a revoked Google session closes
the app's surfaces.

Under it:

```yaml
mobile/lib/sync/sync_screen.dart:161-191:
  _NextPassState._reread: core.schedule(), then a one-shot
  Timer(1s) re-armed after every read, cancelled only in dispose;
  a failed read is caught (`on Object`) and the next second asks again
mobile/lib/sync/widgets/sync_status_action.dart:65-68,
mobile/lib/sync/widgets/systemic_hold_banner.dart:51:
  SyncScreen is pushed as a MaterialPageRoute over the list
mobile/lib/main.dart:107-110,131-144:
  a PhaseChanged swaps the root widget; nothing pops pushed routes
mobile/lib/auth/account_screen.dart:231:
  the in-app sign-out does popUntil(isFirst) - that path is covered
core/.../application/session.rs:367-400:
  the_server_signed_this_device_out moves to Phase::NoAccount on its
  own, after any command answered signed-out - the uncovered path
```

`SyncPresence` already knows the open phase can end under a read
("It outlives none of its reads"), and `SyncRunning` stops the clock
when the phase leaves open. The next-pass line is the one poller in
the slice that is not tied to either.

Open questions:

- **Which owns the stop.** (a) the line stops when the presence is
  disposed; (b) the screen pops itself when the phase leaves open;
  (c) any pushed route over the open phase is popped on the swap, in
  `main.dart`, which would also cover the editor and the account
  screen left over a revoked device. (c) is the user-facing fix; (a)
  alone stops the traffic but leaves the stale screen.
- Whether the same holds for the other routes pushed over the open
  phase (editor, trash, labels, copy review) — likely, and a reason to
  prefer (c).
- Added 2026-09-25, from `B133`'s preparation and review: the editor
  is one such route. When the server drops the account while a note is
  open, `B133`'s lock holds the editor where it stands, says why once,
  and stays over the connect screen until back
  (`mobile/lib/notes/editor/note_editor_screen.dart:272-284`
  `_followTheLock`, at 4c15ab2). Option (c) would take it off with the
  rest.

# Goal

Once the account leaves the open phase, no sync surface is left on
screen and nothing asks the core for a `Schedule`.

# Acceptance Criteria

- With the sync screen open, a `PhaseChanged` away from `open` leaves
  the sync screen off the screen.
- A widget test: after the phase changed, advancing the clock by
  several seconds sends no `Schedule` through the fake core.
- `cd mobile && fvm flutter analyze` clean, `fvm flutter test` green,
  `cairn arch check` clean.

# Evidence

- `F115`'s review, 2026-09-22 — the finding this carries over
- `mobile/lib/sync/sync_screen.dart:161-191`
- `mobile/lib/main.dart:107-110`
- `core/crates/keepclone-core/src/application/session.rs:367-400`
