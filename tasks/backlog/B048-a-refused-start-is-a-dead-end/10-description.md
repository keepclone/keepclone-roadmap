# Give a phone whose core will not start a way out

# Abstract

A database written by an earlier build makes `start()` refuse, and the
screen that says so has no retry, no sign-out and no way to clear the
device — force-quitting brings back the same screen.

A keystore that does not answer within 5 s at start lands on the same
screen ("the core did not start: … secureStoreUnavailable (the
keystore did not answer)"), with no Try again, although the cause is
transient and a second start would most likely pass. That trigger is
an ordinary phone's (widened from `F148`'s findings, 2026-09-26).

# Context

```yaml
mobile/lib/main.dart:88-104
  _settle catches the refusal and sets _refusal, which is never cleared
mobile/lib/main.dart:130-134,155-169
  build renders _Probe - an AppBar and a centred Text, no actions
mobile/lib/notes/list/notes_list_screen.dart:63,93-102,200-224
  the same shape of failure after Phase.open gets _Trouble, with a
  retry
```

Found on a handset during `F112`: the device held a database from an
earlier build, the core refused to open it, and the app had nothing to
offer. The startup refusal is the one place with no retry, and it is
the place a person cannot get past by any other route — every later
failure is behind a screen with an escape.

Nothing about the account is lost: the keyring and the token are
intact, and a fresh database would enrol again. The app simply never
offers it.

`B049` is why the screen also names the wrong reason.

## The keystore that did not answer in time (widened 2026-09-26)

Found in `F148`'s execution (its `40-log.md`, "Dead ends on the
device", and `50-result.md`, Findings to file, 2): on an emulator
starved by a host load of 12-18 the app drew "the core did not start:
CoreRefused(Failure.secureStoreUnavailable(message: the keystore did
not answer))" and Android raised an ANR. The line numbers above are
from the task's creation; at main `77dfd0f6` the same code reads:

```yaml
mobile/lib/core/secure_store_adapter.dart:
  30-35   every read, write and remove raced against timeout = 5 s
  64-71   a TimeoutException answers ShellStoreError(unavailable: true,
          "the keystore did not answer")
core/crates/keepclone-core/src/application/session.rs:
  233-237 Start: settle() reads the keyring and the token through the
          port; an error answers refused(SecureStoreUnavailable)
  270-280 settle: two reads, one after the other (up to 2 x 5 s)
  700-708 store_refusal: "the two states a person can act on get a
          variant each" - but the shell gives the person no act
core/crates/keepclone-core/src/application/messages.rs:830-836
  SecureStoreUnavailable: "none in this worker, or a device that has
  not been unlocked since it booted"
mobile/lib/main.dart:
  43-58   main: the theme read (ThemeModeStore, 1 s timeout) runs
          before runApp, over the same SecureStoreAdapter
  118-134 _settle: startSession(); a refusal sets _refusal for good
  178-181 build: _refusal draws _Probe('the core did not start: ...')
  218-233 _Probe: an AppBar and a Text, no action
```

The two questions `F148` left, grounded:

```yaml
does_the_keystore_read_block_the_ui_thread: >-
  Not by itself. flutter_secure_storage 11.2.0 (pubspec ^11.2.0) posts
  every call to its own HandlerThread (FlutterSecureStoragePlugin.java
  onMethodCall, "Run all method calls inside the worker thread instead
  of the platform thread"), and the Dart side awaits it. The ANR's
  cause is not established from the code; the likeliest reading is the
  starved emulator's own main thread. What the code does show: the
  worker is ONE serial thread, so a theme read that Dart gave up on at
  1 s keeps the worker busy while the core's first read waits behind
  it, inside the core's own 5 s budget.
is_there_a_retry: >-
  No. _refusal is never cleared and _Probe has no action. A retry is
  cheap for this cause: a refused Start leaves the session Closed and
  re-reads both entries on the next Start (settle), so sending
  Command.start again is the whole retry - no B047 (a dead actor) is
  involved.
```

**The old client waited.** `frontend/`'s `SecureSessionStore.read`
awaits `FlutterSecureStorage.read` with no timeout, so a slow keystore
held the launch until it answered and never became a dead end. The
new shell's 5 s bound is right for the core (a hang mid-enrolment
must not hold its thread for ever), but without a Try again it turns
a slow keystore into a screen only a force-stop leaves.

### Placement: v2.0 (moved from v2.1)

`D023` kept this out of version 1 because its only trigger was "a
database from an earlier build; nothing has shipped". The keystore
timeout is a trigger a person on an ordinary phone can meet - a
keystore slow after boot or under memory pressure - and the old
client allowed that phone in. The Try again is the version-1 half;
the way off the device for a database that will not open is not
needed while nothing has shipped, and may split back to v2.1 when
this is prepared.

## Open questions (added 2026-09-26)

1. Should a keystore timeout at start be retried by the shell on its
   own (once, after a pause) before the screen offers Try again, as
   the old client's unbounded wait effectively did?
2. What does the screen say for it - the refusal's kind, or a
   sentence ("Your phone's secure storage did not answer. Try
   again.")? `B049` owns the wording of the database case.

# Goal

A person whose core will not start can do something about it from the
screen that tells them.

# Acceptance Criteria

- The refusal screen offers a retry that actually re-runs the start,
  and clears the refusal when it succeeds.
- It offers a way off the device — signing out, or clearing this
  device's data — with what that costs stated plainly before it is
  done.
- A widget test drives a refused start, presses the retry against a
  fake that then succeeds, and asserts the app reaches the list.
- A start refused `secureStoreUnavailable` offers the same Try again,
  and a widget test drives it: a store fake that times out once, then
  answers, reaches the phase's screen after the press.
- The behaviour is checked by hand on a handset with a stale database,
  and the verdict recorded.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F112`'s review — found on the phone; a database from an earlier
  build makes `start()` refuse and the screen is a dead end
- `mobile/lib/main.dart:88-104`, `:130-134`, `:155-169`
- `mobile/lib/notes/list/notes_list_screen.dart:200-224` — the shape
  this should have
- `B049` — the reason shown is the wrong one
- `B040` — the core-side session that cannot be recovered either
- `F148`'s `40-log.md` ("Dead ends on the device") and `50-result.md`
  (Findings to file, 2) — the keystore timeout and the ANR, on an
  emulator at host load 12-18
- `mobile/lib/core/secure_store_adapter.dart:30-35, 64-71`,
  `core/crates/keepclone-core/src/application/session.rs:233-280`,
  `mobile/lib/main.dart:43-58, 118-134, 178-181` at `77dfd0f6`;
  `frontend/lib/auth/data/session_store.dart:45-54` (no timeout)
