# Offer a way off a phone whose database will not open

# Abstract

A phone whose database will not open — a stale file an earlier build
wrote, or a corrupt one — starts to "keepclone could not open its
notes on this phone." (`B048`) and nothing else. There is no session,
so there is nothing to sign out through: today the only way off is
Android's own Settings → Apps → keepclone → Storage → Clear storage,
which the app never names.

The way off is a flow of its own: the shell clears this device — the
database file and both keystore entries — behind a confirmation that
says what it costs first, and the start begins again on an empty
device that enrols like a new one. Or the Android route is documented
and the screen points at it. Which one is the open question.

This is the half `B048` split off on 2026-09-26 (its plan, veto item
1): a retry cannot cure a database that will not open, so B048 gives
the case a sentence and no button.

# Context

```yaml
mobile/lib/main.dart:
  31-32   _databaseFile = 'keepclone.sqlite', in the application
          support directory (46-56: the path handed to
          BridgeCoreClient.starting)
  118-134 _settle: a CoreUnavailable at start becomes the refusal;
          B048 turns it into its sentence, with no Try again
mobile/lib/core/secure_store_adapter.dart:8-19, 31-56
  ShellSecureStore: read / write / remove by name over
  flutter_secure_storage - the port both entries live behind
core/crates/keepclone-core/src/ports.rs:36-48
  the two entries: DEVICE_TOKEN_ENTRY "device_token" and
  KEYRING_ENTRY "keyring", "lost, kept and cleared on different
  occasions"
mobile/lib/settings/theme_mode_store.dart:8-16, 34
  a third entry, "shell.theme_mode" - a device preference the core's
  sign-out leaves where it is
core/bindings/flutter/src/actor.rs:
  189-202 start: a failed Actor::spawn leaves the slot None
  263-275 open: Storage::open and Session::new, each mapped to
          CoreUnavailable::cannot_open
core/bindings/flutter/src/api.rs:141-149
  CoreUnavailableKind: NotStarted / CannotOpen / Stopped
core/crates/keepclone-core/src/storage.rs:91-105
  StorageError: Database(..) and SchemaAhead { found, known } - what
  a database that will not open says, once B049 lets it through
core/crates/keepclone-storage/src/lib.rs:221
  journal_mode WAL: the database is three files, not one
core/crates/keepclone-core/src/application/session.rs:233-280
  Start: settle() reads the keyring and the token; a store error
  answers refused(SecureStoreUnavailable / SecureStoreRefused). A
  database that will not open never gets this far - there is no
  session to answer Start, which is why it arrives as CoreUnavailable
```

What is known:

```yaml
no_session_no_sign_out: >-
  Sign-out is a command the session serves; a database that would not
  open means no actor, so every command, SignOut included, answers
  CoreUnavailable. The clearing has to be the shell's, outside the
  core: remove the database file (and its -wal and -shm), then
  remove device_token and keyring through the SecureStoreAdapter.
what_clearing_costs: >-
  Whatever this device held that the server does not: edits not yet
  pushed, and every note if this was the only device and there is no
  recovery kit (doc/recovery.md, "I lost my phone and it was my only
  device" - notes are gone without the kit). The confirmation says
  that before it acts.
after_clearing: >-
  The device is a new device: Start settles NoAccount and the person
  connects and enrols again, as doc/recovery.md describes for a
  replacement phone ("Use your recovery kit on a new device").
the_theme_entry: >-
  shell.theme_mode survives sign-out on purpose; a clear that mirrors
  sign-out keeps it. Android's clear storage removes it too.
the_old_client: >-
  frontend/ offered nothing on a device: platform_storage_native.dart
  (44-47) - "a file that will not open here is a broken install and
  fails the way it always did". Only the browser got a page
  (storage_unavailable.dart, StorageUnavailableApp), and that page
  "offers no retry" and no clearing either.
google_keep: >-
  Keep has no in-app "clear this device"; a phone's Keep data is
  cleared through Android settings (Clear storage), and the notes come
  back from the account on the next sign-in. Keep's server holds the
  plaintext; here a device may hold the only copy of unpushed edits,
  which is what makes the warning load-bearing.
```

Assumptions:

- After the clear, a fresh `bindings.start` over a new
  `BridgeCoreClient` can spawn over an empty file in the same process,
  because a failed spawn left the slot `None` (`actor.rs:189-202`);
  otherwise the flow ends by asking for the app to be reopened.
- `B049` lands first, so the screen can tell a database that will not
  open (`CannotOpen`) from a dead thread (`Stopped`, `B047`) and offer
  the clear for the first only.

## Open questions

```yaml
button_or_documented_route: >-
  Is the way off a "Clear this device" button on B048's refused start
  screen, with a confirmation naming the cost - or is Android's Clear
  storage documented (user docs and the screen's sentence) and no
  flow built? The button is a destructive action the app can reach
  without a session; the documented route costs nothing to build but
  leaves a person to find Android's settings on their own.
which_refusals_offer_it: >-
  SchemaAhead only, every CannotOpen, or any CoreUnavailable but
  Stopped - decided against what B049 makes visible.
in_process_or_relaunch: >-
  Whether the flow restarts the core in the running app or ends on
  "reopen keepclone" (the assumption above, to be checked).
```

# Goal

A person whose phone cannot open keepclone's notes has a stated way
off the device, and learns what it costs before taking it.

# Acceptance Criteria

- A start that fails because the database will not open says what
  the person can do, not only what went wrong.
- If the way off is in the app: it asks for a confirmation that says
  unpushed edits on this device are lost and names the recovery kit;
  confirmed, it removes the database file with its `-wal` and `-shm`
  and both keystore entries (`device_token`, `keyring`), and the app
  reaches the connect screen of an empty device. Cancelled, nothing is
  removed. A removal that fails is said, not swallowed.
- If the way off is documented: the refused screen names Android's
  Clear storage, and the user-facing recovery page says the same.
- Widget tests over the fakes cover the confirmation, the cancel, and
  a failed removal; the clear reaches no session command.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `B048`'s `10-description.md` ("Split: the way off the device") and
  `30-plan.md` (veto item 1; its sentence table gives `CoreUnavailable`
  no Try again)
- `B049` — the reason the core refused is dropped today, so the screen
  cannot yet tell a stale database from anything else
- `F112`'s review — the stale database, found on the handset
- `mobile/lib/main.dart:31-32, 46-56, 118-134`,
  `mobile/lib/core/secure_store_adapter.dart:8-56`,
  `mobile/lib/settings/theme_mode_store.dart:8-34`,
  `core/crates/keepclone-core/src/ports.rs:36-48`,
  `core/bindings/flutter/src/actor.rs:189-202, 263-275`,
  `core/bindings/flutter/src/api.rs:141-149`,
  `core/crates/keepclone-core/src/storage.rs:91-105`,
  `core/crates/keepclone-core/src/application/session.rs:233-280`
  at `2f34edc0`
- `doc/recovery.md` — a lost only device without the kit loses its
  notes; a new device connects with the kit
- `frontend/lib/platform_storage_native.dart:44-47`,
  `frontend/lib/storage_unavailable.dart` — the old client offered
  nothing on a device
