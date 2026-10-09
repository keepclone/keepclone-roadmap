# Let the app recognise storage that cannot keep a write-ahead log

# Abstract

keepclone writes every change to a second file first, a write-ahead
log, and copies it into the notes database later. If the storage the
app runs on cannot hold that log, the app will not open its notes and
says only "keepclone could not open its notes on this phone." Inside
the app this refusal looks like any other database error, so no screen
can tell the person that the storage is the problem, or that clearing
the app's data would not help.

# Context

What a person sees today, whatever the cause: the start screen's
sentence "keepclone could not open its notes on this phone.", with no
Try again. The cause reaches the app's log as text and nowhere else.

Where the refusal comes from, at `295fee67`:

```yaml
core/crates/keepclone-storage/src/lib.rs:
  45-55    Storage::open; every open chooses the journal
  215-237  choose_the_journal: PRAGMA journal_mode = WAL (224); any
           answer but wal or memory is JournalModeRefused { granted }
core/crates/keepclone-core/src/storage.rs:
  107-125  the facade's From; 115-117 fold the refusal into
           StorageError::Database(text)
core/bindings/flutter/src/actor.rs:
  263-275  open: Storage::open(..).map_err(CoreUnavailable::cannot_open),
           so start() throws CoreUnavailable { CannotOpen, message }
core/bindings/flutter/src/api.rs:
  145-180  CoreUnavailable { kind, message }; CoreUnavailableKind is
           NotStarted, CannotOpen, Stopped
  470-509  CoreStorageError, the CoreStorage handle's error; only the
           Dart package's own test opens that handle, never the app
mobile/lib/core/bridge_core_client.dart:77-87
  the refusal start() threw is logged as a WARNING and dropped; the
  next command is refused NotStarted
mobile/lib/start_screen.dart:33-37, 62-67
  any CoreUnavailable is StartStop.noCore, the sentence above
```

SQLite does not fail when it cannot keep the log: the pragma answers
the journal mode it kept, `delete`. That happens where the file system
offers no shared memory or no locking, for example a network share.
The phone's own app storage, where `mobile/lib/main.dart:52-59` puts
the database, can hold the log, so on today's phone this refusal is
not expected. A directory the app cannot write is a different failure:
SQLite raises "attempt to write a readonly database" or "unable to
open database file", and that stays `CannotOpen`.

It matters to the next tasks on the same screen. `B049` carries the
start's reason to the screen. `B176` offers to clear this device's
data, which cures a damaged database file and does not cure storage
that cannot hold the log. Neither can tell the two apart without a
kind.

Decided in preparation, open to veto (`30-plan.md`): the refusal gets
its own kind on what `start` throws, the core still refuses rather
than running without the log, and no words on screen change here.

# Goal

When the storage cannot hold the write-ahead log, the app learns that
by a kind it can branch on, not by a message it would have to read.

# Acceptance Criteria

- Starting the core over a database that will not take the
  write-ahead log refuses with its own kind, `JournalModeRefused`, and
  not `CannotOpen`; its message still names the journal mode SQLite
  kept.
- The `CoreStorage` handle's `open` refuses the same database with
  the same kind.
- The facade's `StorageError` carries the refusal as its own variant,
  with the mode; `storage.rs` no longer turns it into `Database`.
- Every other failure to open arrives as it does today.
- The start screen shows the same sentence as before.
- `core/doc/architecture/storage.md` and `bindings.md` say how the
  refusal reaches a shell.
- The core's checks, the binding's regeneration check and the mobile
  checks are clean.

# Evidence

- `T024`'s `50-result.md` Follow-up: "the lead's call, not taken here"
- `core/crates/keepclone-storage/src/lib.rs:215-237`, `:253-259`
- `core/crates/keepclone-storage/tests/storage.rs`:
  `a_database_that_will_not_take_the_write_ahead_log_is_refused_by_name`
- `core/crates/keepclone-core/src/storage.rs:107-125`
- `core/bindings/flutter/src/actor.rs:263-275`
- `core/bindings/flutter/src/api.rs:145-180`, `:470-509`
- `mobile/lib/core/bridge_core_client.dart:77-87`,
  `mobile/lib/start_screen.dart:33-37`
- `core/doc/architecture/storage.md`, "The answer is read back, and a
  refusal is an error"
- `B049`, `B176`: the screen that will say the reason, and the way off
  the device that must not be offered for this refusal
