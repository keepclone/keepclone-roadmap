# Let a person start over on a phone whose notes will not open

# Abstract

When the notes database on a phone will not open (a file an earlier
build wrote, or a corrupt one), the app says "keepclone could not open
its notes on this phone." and offers nothing more. There is no account
session to sign out of, so the only way to start over is Android's
Settings → Apps → keepclone → Storage → Clear storage, which the app
never names and which warns about nothing. The person is stuck on a
screen with no action.

# Context

At `efe947c0` (B049, B177 and B205 have landed):

```yaml
mobile/lib/start_screen.dart:
  11-104  StartStop: one fixed sentence per refusal. schemaAhead,
          deviceFull and journalModeRefused have their own; noCore
          (CannotOpen, Stopped, NotStarted) says "keepclone could not
          open its notes on this phone." None offers Try again
  180-205 _Stopped draws the sentence and, where offered, Try again
mobile/lib/main.dart:
  42      _databaseFile = 'keepclone.sqlite', in the support directory
  86-94   main builds one BridgeCoreClient and hands it to KeepcloneApp
  233-246 _attempt: a refused start becomes a StartStop
  366-373 NoAccount draws the connect screen, Enrolled the opening
          screen ("Opening your account…"), which sends Open
mobile/lib/core/bridge_core_client.dart:59-73, 85-88
  BridgeCoreClient.starting: bindings.start over the store's three
  callbacks; a refused start is kept and thrown for every command
core/bindings/flutter/src/actor.rs:189-249
  the process's one slot; start_in holds its guard for the whole call,
  and a refused spawn leaves it empty, so a later start spawns a fresh
  actor over the path it is given
core/crates/keepclone-core/src/application/session.rs:744-759
  phase_holding: bound, keyring and token make Enrolled; an empty
  database settles NoAccount whatever the keystore holds
core/crates/keepclone-core/src/enrolment.rs:
  196-210 sign_out: both entries removed, then every table emptied
  400-427 bind: the account's settings id is derived from the keyring;
          the server address is written into the database; the token
          last
core/crates/keepclone-core/src/device.rs:72-85
  server_base_url: a meta row, so it goes with the database
core/crates/keepclone-core/src/storage.rs:42-51
  "a shell that could empty the database while the secret store went
  on holding the keyring would have a way to strand an account"
core/crates/keepclone-storage/src/lib.rs:199-238
  journal_mode WAL: the database is the file and its siblings
mobile/lib/auth/widgets/confirm_sign_out.dart:14-27
  the sign-out question, the closest the app has to this one
doc/recovery.md:42-48, 183-193
  an only device lost without the kit loses its notes; sign-out
  deletes the local copy with its keys
```

What is known:

```yaml
no_session_no_sign_out: >-
  A database that will not open means no actor, so every command,
  SignOut included, fails. Start over is not a command: it runs where
  no session exists.
what_it_costs: >-
  Every change on this phone that never reached the server. The keys
  stay (RFC020 b), so nothing else is lost: a person with no recovery
  kit and no other signed-in device keeps every note that reached the
  server.
after_it: >-
  The phone keeps its account: the core binds it again from the kept
  keyring and device token and the server address, and the notes
  download with nothing typed. Today an empty database settles
  NoAccount whatever the keystore holds (session.rs phase_holding),
  and the server address lives only in the database (device.rs
  server_base_url); both change under b.
keys_kept_decided: >-
  RFC020, accepted 2026-10-17 with option b. The maintainer chose the
  longer build over the warning: the keys are intact, so deleting
  them would turn a broken file into the loss of the account.
the_old_client: >-
  frontend/ offered nothing on a device: a file that would not open
  was a broken install (platform_storage_native.dart:44-47).
google_keep: >-
  Keep has no such screen. It keeps no local store a person can lose:
  its server holds the plaintext, and Android's Clear storage brings
  everything back on the next sign-in. Here a phone may hold the only
  copy of unpushed changes, so the question before the action matters.
```

Decided in preparation (`30-plan.md`, "Open to veto"):

- The way off is a "Start over" button on the start screen, behind
  one question. Android's Clear storage is not the answer the app
  gives.
- Only the shared "could not open" sentence offers it; a newer
  version's file, a full phone and storage without the log each have
  a cure that loses nothing, or one start over would not give.
- The core removes the database and its side files only, through a
  binding function that refuses while a started core holds the
  database. Both keys stay (RFC020 b).
- The core keeps the server address in a third secure-store entry,
  written at enrolment and removed at sign out, so starting over types
  nothing (RFC020 b, the user review's preference).
- In the same call, the core binds the fresh database to the account
  from the kept keyring and address. No new phase and no new command:
  the next start settles Enrolled, and the opening screen downloads
  the notes.
- The question names the unsynced changes as the loss and says the
  person stays signed in; it does not mention keys or the kit.

# Goal

A person whose phone cannot open keepclone's notes can start over on
that phone, is told what that costs before it happens, and keeps every
note that reached the server without a recovery kit or a second device.

# Acceptance Criteria

- A start refused with the shared "could not open its notes" sentence
  offers Start over; no other refusal does.
- Start over first asks a question that says the notes on this device
  are removed and come back from the server, and that changes not yet
  on the server are lost. Cancelled, nothing is removed.
- Confirmed, the database with its SQLite side files is removed; the
  keyring, the device token, the server address, the theme and log
  level choices and the log on the phone stay. The app then binds the
  account again from what stayed and downloads the notes, without
  being reopened and with nothing typed.
- The server address is kept outside the database from enrolment on
  and removed at sign out; `doc/encryption.md` and `doc/security.md`
  say what the device holds.
- A device token the server no longer honours ends where it ends
  today: the phone is signed out and the person connects again.
- A removal that fails is said on the screen and in the log, and Start
  over can be tried again. No thrown value is rendered.
- Start over sends no command to a session, and removes nothing while
  a started core holds the database.

# Evidence

- `F112`'s review: the stale database, found on the handset
- `B048` ("Split: the way off the device"), `B049`'s `30-plan.md`
  (rows 6-9, "Lines with the neighbours")
- RFC020 (accepted b, 2026-10-17) and its engineering and user
  reviews
- The files in Context, at `efe947c0`
- `doc/recovery.md` — what a lost only device without the kit costs
- `doc/principles/P001` r3 — a rule the same on every platform is the
  core's
