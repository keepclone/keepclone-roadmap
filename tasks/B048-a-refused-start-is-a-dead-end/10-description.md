# Try the start again when the phone's keystore is slow, and say why it stopped

# Abstract

A keystore that does not answer within 5 s at start lands on "the core
did not start: … secureStoreUnavailable (the keystore did not answer)",
a screen with no Try again, although the cause is transient and a
second start would most likely pass. That trigger is an ordinary
phone's: a keystore slow after boot or under memory pressure (widened
from `F148`'s findings, 2026-09-26).

The shell tries the start again on its own, then offers Try again, and
says in a sentence why the core would not start instead of printing
the refusal.

A database written by an earlier build — the task's original trigger —
lands on the same screen, and a retry cannot cure it: the way off the
device it needs leaves this task for one of its own in v2.1 ("Split"
below).

# Context

```yaml
mobile/lib/main.dart:
  43-58   main: the theme read (ThemeModeStore, 1 s timeout) runs
          before runApp, over the same SecureStoreAdapter
  118-134 _settle: startSession(); a refusal sets _refusal for good
  178-181 build: _refusal draws _Probe('the core did not start: ...')
  218-233 _Probe: an AppBar and a Text, no action
mobile/lib/core/secure_store_adapter.dart:
  30-35   every read, write and remove raced against timeout = 5 s
  64-71   a TimeoutException answers ShellStoreError(unavailable: true,
          "the keystore did not answer")
core/crates/keepclone-core/src/application/session.rs:
  233-237 Start: settle() reads the keyring and the token through the
          port; an error answers refused(SecureStoreUnavailable)
  270-280 settle: two reads, one after the other (up to 2 x 5 s)
core/bindings/flutter/src/api.rs:141-149
  CoreUnavailableKind: notStarted / cannotOpen / stopped - the binding's
  own "no core to answer with", thrown by every command
mobile/lib/auth/opening_screen.dart:80-110
  the shape this should have: a sentence and a Try again
```

Found first on a handset during `F112` (a database from an earlier
build), then in `F148`'s execution (its `40-log.md`, "Dead ends on the
device", and `50-result.md`, Findings to file, 2): on an emulator
starved by a host load of 12-18 the app drew the keystore refusal and
Android raised an ANR.

```yaml
does_the_keystore_read_block_the_ui_thread: >-
  No. flutter_secure_storage 11.2.0 posts every call to one serial
  HandlerThread, and its first call in a process initialises the
  storage cipher from the Android keystore (FlutterSecureStorage
  .initialize). The ANR's cause is not established from the code; the
  likeliest reading is the starved emulator's own main thread. What
  the code does show: the theme read is the process's first call, so
  it pays the keystore's start-up; when Dart gives up on it at 1 s the
  worker is still busy, and the core's first read waits behind it
  inside its own 5 s budget.
is_a_retry_cheap: >-
  Yes. A refused Start leaves the session Closed and re-reads both
  entries on the next Start (settle), so sending Command.start again
  is the whole retry. B047 (a dead actor) is not involved.
```

**The old client waited.** `frontend/`'s `SecureSessionStore.read`
awaits `FlutterSecureStorage.read` with no timeout, so a slow keystore
held the launch until it answered. The new shell's 5 s bound is right
for the core (a hang mid-enrolment must not hold its thread for ever);
the retries are what give the slow phone back the old client's wait.

## Split: the way off the device (v2.1)

`D023` kept this task out of version 1 because its only trigger was a
database from an earlier build, and nothing has shipped. That half —
a phone whose database will not open, and a way to clear this device
with what it costs stated first — is a flow of its own: no session
exists to sign out through, so clearing means removing the database
file and both keystore entries from the shell, behind a confirmation.
It goes to a v2.1 task of its own, after `B049` (the reason shown is
the wrong one). Here, that case gets its sentence and nothing else.

# Goal

A phone whose keystore is slow at start reaches its account without a
force-stop, and a start that fails says why in words a person reads.

# Acceptance Criteria

- A start refused `secureStoreUnavailable` is sent again by the shell
  on its own, twice, after a pause each; the screen shows a progress
  indicator and "Starting…" meanwhile, and a second line once a start
  has failed.
- When those fail too, the screen says "The phone's keystore did not
  answer. Try again." and offers Try again, which sends one more
  start; a start that succeeds routes on the phase as today.
- Every other refusal at start has a fixed sentence (the plan's
  table); none renders the thrown value, and each attempt's refusal is
  logged once.
- A `CoreUnavailable` at start offers no Try again: `Command.start`
  cannot cure it.
- Widget tests over the fake: a start refused like the core refuses
  shows the sentence and Try again; a retry that succeeds shows the
  phase's screen; an automatic retry that succeeds shows it without a
  press.
- The emulator step in the plan is run on the next APK batch and its
  verdict recorded, or recorded as not reproducible.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F148`'s `40-log.md` ("Dead ends on the device") and `50-result.md`
  (Findings to file, 2) — the keystore timeout and the ANR, on an
  emulator at host load 12-18
- `F112`'s review — the stale database, found on the phone
- `mobile/lib/core/secure_store_adapter.dart:30-35, 64-71`,
  `core/crates/keepclone-core/src/application/session.rs:233-280`,
  `mobile/lib/main.dart:43-58, 118-134, 178-181, 218-233` at `2f34edc0`
- flutter_secure_storage 11.2.0,
  `android/.../FlutterSecureStoragePlugin.java` (one `HandlerThread`)
  and `FlutterSecureStorage.java:241` (`initialize` on the first call)
- `frontend/lib/auth/data/session_store.dart:45-54` (no timeout)
- `B049` — the reason shown for a database that will not open
