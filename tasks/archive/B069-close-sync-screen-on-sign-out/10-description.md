# Close every screen over the notes when the server signs this device out

# Abstract

When the server signs this phone out while a screen is open over the
notes — the sync screen, a note, the account — the app moves to the
sign-in screen underneath but leaves that screen on top: the sync
screen goes on counting "Next sync in 4s… Syncing now" for a sync that
never comes, and a note stays open that can no longer be edited. A
person who removed the phone from the account on a laptop and looks at
the phone sees it still syncing, and only Back shows the sentence that
says the phone was signed out; behind it, the sync screen asks the
app's core for the next sync time every second, for nothing.

# Context

Keep has no such state: a Google account removed from the phone takes
Keep back to its account picker, with nothing of the old account left
open over it.

## What the code does, at 9f22fa4a

```yaml
mobile/lib/main.dart:210-214 _followed:
  a PhaseChanged swaps the widget the home route draws; nothing pops
  the routes pushed over it
pushed over the open phase, on MaterialApp's one navigator:
  the sync screen (sync_status_action.dart:73-83, systemic_hold_banner
  .dart:66-74), the copy review, an editor, the account, devices,
  passphrase and settings screens, and every dialog and sheet
mobile/lib/sync/sync_screen.dart:219-250 _NextPassState._reread:
  Schedule, then a one-shot Timer(1s) re-armed after every read,
  cancelled only in dispose; a refused read is caught and asked again
mobile/lib/auth/account_screen.dart:215:
  the in-app sign-out pops to the first route itself — covered
core/crates/keepclone-core/src/application/session.rs:501-514:
  the_server_signed_this_device_out closes the account and moves to
  NoAccount(signedOut) on its own, after any command answered signed
  out — the uncovered path. The records stay on the device
mobile/lib/notes/editor/note_editor_screen.dart:318-332 _followTheLock:
  an editor whose read is refused NoAccount locks and says so, and
  stays over the connect screen until back (B133 left this to B069)
```

`SyncRunning` stops the clock when the phase leaves open, and
`SyncPresence` outlives none of its reads. The routes pushed over the
phase are not under either: they sit on `MaterialApp`'s navigator,
above the phase (`mobile/doc/architecture/sync.md`, "A pushed route is
not under `SyncRunning`").

## A pop after an await can take the screen beneath

A popped route stays mounted through its exit animation, so a screen
that closes itself after a reply, guarded by `mounted` alone, pops the
route beneath it when its own route was already popped. The editor's
back and the colour sheet already guard on the route still being
current. These do not, at 9f22fa4a:

```yaml
mobile/lib/auth/recovery_kit_dialog.dart:117-141 _saveIt:
  pops after MarkRecoveryKitSaved whatever it answered, unguarded
mobile/lib/auth/passphrase_screen.dart:170-197 _changing: mounted only
mobile/lib/sync/copy_review_screen.dart:311-346 _finish,
  _leaveDealtWith: mounted only
mobile/lib/notes/editor/note_editor_screen.dart:1029-1050
  _confirmDeleteForever: mounted only
```

Once the phase's change pops everything to the first route, the route
beneath any of these is the home route itself: a reply landing during
the exit animation would pop the connect screen and leave the app
empty. The server's drop answers every command in flight `NoAccount`
at once, which is exactly that window.

## Decided

Defaults taken under a lead; each is a row of `30-plan.md`'s "Open to
veto".

- Decided: **the phase route owns the stop.** When the phase leaves
  open, every route pushed over it is popped, back to the first —
  option (c) of the task as filed. The line stopping on its own (a)
  stops the traffic and leaves the stale screen; the sync screen
  closing itself (b) leaves the editor and the account screens over the
  connect screen. `B133`'s accepted record hands the editor case here.
- Decided: **the scope is every screen and dialog over the open
  phase**, not the sync screen alone — the same rule covers all of
  them. Title and Goal say so.
- Decided: **a screen that closes itself after a reply closes only its
  own route**, at the four places above, as the editor and the colour
  sheet already do. Without it, (c) turns a rare race into an empty
  app.
- Decided: the next-pass line in `sync_screen.dart` is not changed: it
  is disposed with its route.

# Goal

Once the account leaves the open phase, nothing of it is left on
screen: the person sees the screen that phase draws, with its sentence,
and nothing asks the core for a `Schedule`. Nothing that closes itself
afterwards takes that screen away.

# Acceptance Criteria

- With the sync screen open, the server's sign-out leaves the connect
  screen on screen, with "This device was signed out…", and the sync
  screen gone.
- After that move, no `Schedule` is sent, however long the app stays
  on the connect screen.
- Every other screen or dialog open over the notes when the phase
  leaves open — an editor, the account screen, the recovery-kit
  question — is gone as well.
- The recovery kit's Saved, a passphrase change, the copy review's
  choices and the editor's Delete forever close only their own route:
  when it is already gone as their reply lands, the screen beneath
  stays.
- The in-app sign-out still lands on the connect screen with its
  snackbar.
- The docs say a phase leaving open ends every route over it, and that
  `mounted` alone does not guard a pop; none still hands the editor
  over the connect screen to `B069`.
- `cd mobile && fvm flutter analyze` clean, `fvm flutter test` green,
  `fvm dart format .` leaves nothing, `cairn arch check` clean.

# Evidence

- `F115`'s review, 2026-09-22 — the finding this carries over
- `B133`'s description and result, 2026-09-25 ("editor_over_connect_
  screen (B069 option c)")
- `mobile/lib/main.dart:210-214`, `mobile/lib/sync/sync_screen.dart:
  219-250`, the four sites above (at 9f22fa4a)
- `core/crates/keepclone-core/src/application/session.rs:501-514`
- `mobile/doc/architecture/editor.md:615-623` and
  `mobile/lib/notes/colour/note_colour_sheet.dart:62-71`: the
  exit-animation pop, already guarded there
