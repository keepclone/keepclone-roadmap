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

At `7a590648`, read against the tree `B049` leaves (its `30-plan.md`):

```yaml
mobile/lib/start_screen.dart:
  11-67   StartStop: one fixed sentence per refusal. After B049,
          schemaAhead, deviceFull and journalModeRefused have their own
          sentences; noCore (CannotOpen, Stopped, NotStarted) keeps
          "keepclone could not open its notes on this phone." None of
          them offers Try again
mobile/lib/main.dart:
  42      _databaseFile = 'keepclone.sqlite', in the support directory
  86-94   main builds one BridgeCoreClient and hands it to KeepcloneApp
  229-241 _attempt: a refused start becomes a StartStop (B177 edits it)
mobile/lib/core/bridge_core_client.dart:53-67
  BridgeCoreClient.starting: bindings.start over the store's three
  callbacks; after B049 it keeps the start's refusal
core/bindings/flutter/src/actor.rs:226-242
  start_in: a refused spawn leaves the slot empty, so a later start in
  the same process spawns a fresh actor over the path it is given
core/crates/keepclone-core/src/enrolment.rs:176-189
  sign_out: both keystore entries removed, then every table emptied
core/crates/keepclone-core/src/storage.rs:40-49
  "a shell that could empty the database while the secret store went
  on holding the keyring would have a way to strand an account"
core/crates/keepclone-storage/src/lib.rs:215-238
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
  Every change on this phone that never reached the server. Because
  the keys go too, a person with no recovery kit and no other signed-in
  device loses every note (doc/recovery.md).
after_it: >-
  The phone is a new device: Start settles NoAccount and the person
  connects again, as on a fresh install.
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
- The core removes the database and both keys, through a binding
  function that refuses while a started core holds the database.
- The app starts the core again itself and shows the connect screen;
  the person does not reopen it.

# Goal

A person whose phone cannot open keepclone's notes can start over on
that phone, and is told what that costs before it happens.

# Acceptance Criteria

- A start refused with the shared "could not open its notes" sentence
  offers Start over; no other refusal does.
- Start over first asks a question that says every note on this
  device is removed, that changes not yet on the server are lost, and
  that without a recovery kit or another signed-in device the notes
  cannot be recovered. Cancelled, nothing is removed.
- Confirmed, the database with its SQLite side files and both keystore
  entries are removed; the theme and log level choices and the log on
  the phone stay. The app then shows the connect screen of an empty
  device without being reopened.
- A removal that fails is said on the screen and in the log, and Start
  over can be tried again. No thrown value is rendered.
- Start over sends no command to a session, and removes nothing while
  a started core holds the database.

# Evidence

- `F112`'s review: the stale database, found on the handset
- `B048` ("Split: the way off the device"), `B049`'s `30-plan.md`
  (rows 6-9, "Lines with the neighbours")
- `mobile/lib/start_screen.dart:11-67`, `mobile/lib/main.dart:42,
  86-94, 229-241`, `mobile/lib/core/bridge_core_client.dart:53-67`,
  `core/bindings/flutter/src/actor.rs:226-242`,
  `core/crates/keepclone-core/src/enrolment.rs:176-189`,
  `core/crates/keepclone-core/src/storage.rs:40-49`,
  `mobile/lib/auth/widgets/confirm_sign_out.dart` at `7a590648`
- `doc/recovery.md` — what a lost only device without the kit costs
- `doc/principles/P001` r3 — a rule the same on every platform is the
  core's
