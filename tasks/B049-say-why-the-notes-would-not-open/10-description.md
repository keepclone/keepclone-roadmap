# Say why the app could not open its notes on this phone

# Abstract

When the core refuses to open the notes database, the app says only
"keepclone could not open its notes on this phone.", whatever the
cause. A newer build having written the file, a phone with no room
left and storage that cannot keep the notes safely all read the same,
so the person is not told what would fix it. The real reason reaches
the app and is logged, but every command after it reports "not
started" instead.

# Context

At `7a590648`:

```yaml
core/bindings/flutter/src/actor.rs:
  109-128  Actor::spawn: the open's refusal is the start's answer
  226-242  start_in: a refused spawn leaves the slot empty
  248-257  dispatch_in: an empty slot answers NotStarted
  300-312  open: Storage::open goes through storage_refused;
           Session::new's error (its migrate included) through
           cannot_open, so SchemaAhead and DeviceFull read CannotOpen
  1353     a_database_ahead_of_this_build_is_still_cannot_open
core/bindings/flutter/src/api.rs:
  149-166  CoreUnavailable, CoreUnavailableKind: NotStarted,
           CannotOpen, Stopped, JournalModeRefused
  192-202  storage_refused: JournalModeRefused by kind, the rest
           CannotOpen
core/crates/keepclone-core/src/storage.rs:91-118
  the facade's StorageError: DeviceFull ("the person can fix it, by
  freeing space"), JournalModeRefused, SchemaAhead { found, known }
mobile/lib/core/bridge_core_client.dart:
  42, 76-81  the start's refusal is logged and dropped; the lane
             starts all the same
  134-136    each command then goes to dispatch, which answers
             NotStarted
mobile/lib/start_screen.dart:62-67
  StartStop.of: every CoreUnavailable is noCore, one sentence
mobile/test/core/core_client_test.dart:345-392
  asserts the command after a refused start throws NotStarted
doc/toolbox.md:1142-1148
  an older APK over a newer database "stops at launch on ...
  notStarted" and shows the one sentence; installing the newer APK
  again brings the account back
```

`B048` replaced the rendered "the core has not been started" with a
fixed sentence per kind of refusal. Every `CoreUnavailable` got the
same one, because the kind it saw was always `NotStarted`. `T054` gave
`JournalModeRefused` its own kind so that this task and `B176` could
tell it apart, and kept every other cause `CannotOpen`.

The swallow at the stream is deliberate and stays: an error on the
event stream is one every screen must remember an `onError` for
(`core/doc/architecture/bindings.md`, "`start()` answers a `Future` of
its `Stream`, and throws its refusal").

`7a590648` and `02de26ec` changed the opening screen
(`lib/auth/opening_screen.dart`), which answers `Command.open` after a
start has landed. This task is about the start before it.

Decided in preparation (`30-plan.md`, "Open to veto"):

- The client keeps the start's refusal and throws it for each command
  after it; the actor is unchanged.
- `SchemaAhead` and `DeviceFull` become kinds of their own.
- Each of the three causes gets its own sentence; the core's message
  and the schema numbers stay off the screen and in the log.

Neighbours: `B176` (the way off a phone whose notes will not open)
depends on this task; `B177` (a refused start apart from a later
error) edits the same route's `_attempt`, which this task does not.

# Goal

The sentence a person is shown names the reason the core actually
refused, in words that say what would fix it where something would.

# Acceptance Criteria

- A command sent after a refused start fails with the refusal the
  start gave, not with "not started".
- A start refused because a newer build wrote the database, because
  the phone has no room, or because the storage will not carry the
  write-ahead log each shows its own sentence; any other refusal keeps
  today's sentence. None of them offers Try again.
- No sentence renders the core's message, a kind's name or a schema
  version.
- The event stream still carries no error after a refused start, and
  the test that asserts it is updated rather than deleted.

# Evidence

- `F112`'s review — found on the phone
- `doc/toolbox.md:1142-1148` — the downgrade that produces it
- `core/bindings/flutter/src/actor.rs:300-312`, `:1353`
- `core/bindings/flutter/src/api.rs:149-202`
- `mobile/lib/core/bridge_core_client.dart:42`, `:76-81`
- `mobile/lib/start_screen.dart:62-67`
- `mobile/test/core/core_client_test.dart:345-392`
- `B048` — the screen this reason is shown on

# Noticed

- An "App log" button on a stopped start would let a helper read the
  exact reason; the lead left it out of v2.1 on the milestone goal's
  words, "Nothing new a person can do".
