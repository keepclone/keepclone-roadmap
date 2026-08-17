# Push queued edits on the way out

# Abstract

A note written just before closing waits for the next launch

# Context

The app syncs only while it is in the foreground: a timer owned by
`SyncScheduler`, started when a session and a keyring exist, stopped when
either goes. That is the settled product model — sync when the device is
online and the user opens the app (`ADR-0021`) — and it is fine for reading.

It is not fine for writing. The case is ordinary: open the app, write a
note, close it. Or be interrupted mid-note by a phone call. The edit is
debounced five seconds in memory before it even becomes a queue row, and the
push that would carry it out happens on a timer that stops the moment the
app leaves the foreground. The note is correct on this device and invisible
to every other one until the app is next opened here — which may be days.

`B002` closed the first half. `OnLeavingForeground` calls
`SnapshotQueue.flushAll` when the app stops being visible, so the edit
survives as a durable queue row, and `scheduled_snapshots` recovers whatever
a killed process never got to write down. This task closes the second: use
the same callback to attempt the push, so the edit reaches the server rather
than waiting for the next launch.

Best-effort is the deliberate ceiling here. The operating system grants a
short, unreliable window while an app backgrounds — seconds on iOS, varying
on Android — and this task does not add scheduled background work to widen
it. How much grace each platform really gives is not measured and does not
need to be: the attempt is free when it fails. `F040` is where the outbox
pattern makes delivery reliable.

The keyring is still in memory at this moment, since the app is only just
leaving, so sealing works and no key-availability question arises. That is
what keeps this small, and what distinguishes it from `F040`.

## The two exits are not the same window

`OnLeavingForeground` already separates them, and this task treats them
differently on purpose:

- **`AppLifecycleState.hidden`** — the platform is telling, not asking. The
  callback is started and not awaited, because nothing here may delay the
  app leaving. Whatever the window allows is what gets out.
- **`didRequestAppExit`** — the desktop close button, where the platform is
  *asking*. It is the one exit the app can genuinely wait for, so it does,
  bounded by a timeout. `ApiClient` sets no request timeout of its own, so
  an unbounded await would turn an unreachable-but-hanging server into a
  window that will not close.

# Goal

When the app leaves the foreground, attempt to push what is queued, within
whatever grace the platform gives. Fail quietly and leave the queue intact
when the window closes first — the next launch still syncs it.

# Acceptance Criteria

- Leaving the foreground requests a sync after `B002`'s flush has turned
  pending edits into queue rows, in that order: a push that runs before the
  flush carries the previous version.
- The request goes through the scheduler `T002` created, so it observes the
  same preconditions and the same in-flight guard as a periodic tick. It
  runs the ordinary full flush; no push-only path is added.
- Leaving while signed out is a no-op that reports a skipped precondition,
  not a failure. The queue is still flushed.
- The attempt never delays the app closing unboundedly: it is started and
  not awaited on the visibility path, and awaited under a fixed timeout on
  the desktop exit path, which never answers `AppExitResponse.cancel`.
- A push cut short by the platform, the timeout, or an unreachable server
  leaves the queue rows unsynced and intact; the next launch sends them.
  Nothing is lost and nothing is double-sent.
- The callback is safe to run more than once for a single exit, as
  `flushAll` already is.
- Web gets whatever `hidden` gives a hidden tab and nothing more. A closing
  tab is out of scope; `U006` owns it.
- Tests cover: leaving the foreground flushes then requests a sync; the
  desktop exit path waits for the push and gives up at the timeout; a push
  that fails leaves the queue rows in place; leaving while signed out
  neither throws nor pushes.
- No test reaches the network. Since the app-level test signs in with a real
  session, the exit it now drives must go through an injected transport
  rather than relying on `flutter_test`'s binding answering 400 to
  everything.

# Evidence

- `doc/adr/0021-foreground-sync-and-best-effort-delivery.md` — the decision
  this implements
- `frontend/lib/core/lifecycle/on_leaving_foreground.dart` — the two exit
  paths, already separated; `hidden` is unawaited, `didRequestAppExit` is
  awaited
- `frontend/lib/app.dart:104` — the callback F039 hangs off, with the
  comment `B002` left there reserving it
- `frontend/lib/sync/sync_module.dart` — `syncNow()`, and the module that
  owns the per-session stack
- `frontend/lib/core/network/api_client.dart` — no request timeout
  anywhere, which is why the awaited path needs one
- `B002` — the durability half, and its follow-up naming `didRequestAppExit`
  as the better window
- `F040` — the reliable version of this, in v5
- `U006` — where the closing-tab question went
