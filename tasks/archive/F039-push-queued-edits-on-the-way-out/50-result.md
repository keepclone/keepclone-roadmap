# Commit

```
feat(frontend): deliver the last edit as the app leaves

A note written just before closing was durable but invisible: B002 made
the lifecycle callback flush the debounce buffer into queue rows, and
those rows then waited for the next launch of this device to go out --
possibly days, on a device someone opens rarely.

SyncModule now owns the whole exit: deliverOnTheWayOut flushes the queue
and then asks the scheduler to sync, in that order, because the flush
makes rows and the push reads them. app.dart hands that one method to
OnLeavingForeground in place of the queue's own flush.

The two exits differ in kind, not in length. `hidden` is the platform
telling the app it is going, so the attempt is started and never awaited.
didRequestAppExit -- the desktop close button -- is the platform asking,
and is awaited under a two-second bound: ApiClient sets no request timeout,
so an unbounded wait would turn a silent server into a window that will
not close.

Because the app-level test signs in with a real session, an exit it drives
would have dialled a real address; flutter_test's binding hides that behind
a 400 rather than preventing it. App now takes the client factory AuthModule
was already built to accept, so the test supplies a transport instead.

Closes F039.
```

# Summary

The push half of ADR-0021's exit pair, which `B002` left wired but empty.

The change is small because both halves it needed already existed and were
built expecting it: `OnLeavingForeground` separates the two exits and
already documents that its callback must be safe to run twice, and
`SyncScheduler.syncNow()` already joins a flush in flight rather than
starting a second. What was missing was one method with the ordering in it,
and one line handing that method over.

Three things were settled during preparation rather than here, and are worth
restating because they shaped the result:

- **The exit runs the ordinary full flush** — bootstrap, pull, push, purges
  — rather than a push-only path. A push-only entry point would be a second
  way past the in-flight guard and would invert `SyncEngine`'s documented
  pull-then-push ordering. The cost is one round-trip of the exit window
  spent pulling before the push it exists for.
- **The desktop exit waits, bounded.** `didRequestAppExit` is the only exit
  the platform asks about, which makes it the only one with a real chance of
  delivering. It never answers `AppExitResponse.cancel`.
- **The policy lives in `SyncModule`, not on a widget state**
  (ADR-0022), which is what lets all five behaviours be tested with fakes
  and no widget tree.

# Changes

**New**

- `SyncSkipReason.timedOut` — a skip rather than a failure, deliberately:
  the flush was started and may still be running, the caller merely stopped
  waiting. Logging it at severe would train everyone to ignore severe.

**Changed**

- `sync/sync_module.dart` — takes the `SnapshotQueue` and an injectable
  `exitPushTimeout` (2s), and adds `deliverOnTheWayOut()`. The queue is the
  module's one dependency that is *not* per-session: it outlives every
  session, because what it holds has to survive signing out and back in, so
  it is a plain field and never part of a `SyncActivation`.

  The flush runs even when sync is suspended. Durability does not depend on
  there being a session — the rows just wait — so what a signed-out exit
  skips is the push, not the write.
- `app.dart` — passes the queue to `SyncModule` and hands
  `_syncModule.deliverOnTheWayOut` to `OnLeavingForeground`. `App` keeps its
  own `snapshotQueue` field, which is still what `resumeScheduled()` runs
  from after the first frame.
- `test/support/test_harness.dart`, `test/sync/sync_module_test.dart` — the
  new required argument; both already had a queue in scope.
- `auth/auth_module.dart` — `createApiClient` became nullable with an
  internal fallback, so `null` means "the real one" and a caller can forward
  an optional factory without branching on it.
- `app.dart` — an optional `createApiClient`, forwarded to `AuthModule`. The
  app's one network seam: every authenticated client is built through
  `AuthModule`, so supplying it replaces the transport for the account API
  and for sync at once, and the factory is handed the revocation hook rather
  than installing one, so a faked transport still runs the real reaction to
  a refused token. `main.dart` passes nothing and is unchanged.

`OnLeavingForeground`, `SyncScheduler`, `SyncEngine` and `SnapshotQueue` are
untouched. Who waits stays the widget's decision: the module awaits its own
timeout internally, and on the visibility path the caller does not wait for
the method at all, so that await costs nothing there.

# Tests

`fvm flutter analyze`: no issues. `fvm flutter test`: **287 passed, 8
skipped** — the live-backend suite, which skips itself when nothing is
listening. Those 8 were then run against a real backend (`cd backend &&
docker compose up -d`) and pass, so the push path is exercised end to end
and not only against fakes; the full suite with it running is **295
passing, none skipped**.

New coverage in `test/sync/sync_module_test.dart`, group "on the way out":

- an edit still in the debounce buffer reaches the server when the app
  leaves — which can only pass if the flush ran first, since a push over an
  empty outbox sends no request at all;
- a server that accepts the connection and never answers is abandoned at the
  timeout instead of waited on, and its row stays queued;
- a push the server refuses leaves its row queued — sent, refused, still
  owed, because a row is forgotten only on the ack;
- leaving with nobody signed in still makes the edit durable, builds no
  client and does not throw;
- a second call for the same exit (`hidden`, then an exit request) does not
  send the edit twice.

In `test/app_test.dart`, over a fake server injected through the new seam:

- **the delivery test** — a buffered edit, a lifecycle transition, and the
  note arrives at `/sync/push` with its queue row forgotten. End to end
  through the app's own wiring rather than a stand-in for it;
- **B002's durability test, corrected.** It asserted a queue row exists
  after `hidden`, which a working server now deletes on the ack — it had
  been passing only because the push failed against the binding's 400. It
  now makes the server refuse first, which is what it always meant:
  *durability does not depend on delivery.* The two tests state different
  guarantees, and now each fails for its own reason.

Everything was mutation-checked: reverting the `app.dart` wire fails the
delivery test but not the durability one (the discrimination is real);
removing `flushAll()` fails all five module tests; removing the
`.timeout(...)` makes "a server that never answers" hang until the
30-second test timeout — precisely what it would do to a desktop window;
and making `App` ignore `createApiClient` fails the delivery test, which is
what proves it is not quietly back on the binding's 400.

**What is not covered, stated rather than glossed over.** No test drives
`didRequestAppExit` end to end, so nothing proves the desktop path *waits*
where the visibility path does not. Nor does anything assert that the app
makes no network call it was not given a transport for — `App` still builds
a real client when `createApiClient` is null, which is correct, and no test
guards against a future collaborator opening its own socket. That difference lives entirely in
`OnLeavingForeground`, which `B002` tested directly
(`test/core/on_leaving_foreground_test.dart` — "an exit request is answered
`AppExitResponse.exit` after the callback ran") and which this task did not
touch. What is new here is the bound, and that is tested at the module.

# Documentation

- **ADR-0021** — a 2026-08-10 revision. The decision described a single
  grace window; building it found two that differ in kind, and one of them
  can be awaited. It records why the bound is not a style choice
  (`ApiClient` has no request timeout, so unbounded means a window that will
  not close), why a timeout is reported as a skip, and that the web now has
  a second reason to be its own question — `beforeunload` is synchronous, so
  it cannot await a push at all. The "what is built instead" bullet gains
  the ordering rule. No other ADR's reasoning changes: ADR-0016 is about
  cadence and is untouched, ADR-0022 is followed rather than amended, and
  ADR-0024's question of *which* rows are pushable is `SyncEngine`'s and
  unaffected.
- **`frontend/doc/architecture.md`** — the three places that said this half
  was not built now describe what exists, including the ordering rule, the
  signed-out case and the two exits; the `SyncModule` section explains why
  the queue is the module's one non-per-session dependency. The `AuthModule`
  section gains the network seam and why one choke point covers the whole
  app. Plus a new "things that bit us" entry, below.
- **`doc/architecture.md`** — no change needed. It already described
  ADR-0021's decision, and the decision is now true.

# One thing that bit us

`app_test.dart` signs in with a real session, so the moment the lifecycle
callback started asking for a push, driving the app to `hidden` began
running the whole engine against a real `ApiClient` at
`http://10.0.2.2:8080` — non-routable on a dev box, where a connect attempt
hangs on SYN retries rather than failing fast.

It did not hang, and the reason was nothing in this repository:
`TestWidgetsFlutterBinding` installs an `HttpOverrides` whose client answers
400 to everything. That is worse than a failure, because it is silent — the
test was asserting against a 400 nobody wrote, and would have gone on
"passing" if the app had started calling a real server for real reasons.

This was first written down and left standing, which was the wrong call; it
is now fixed. `App` takes the client factory `AuthModule` was already built
to accept, so the test supplies a transport and the binding's 400 is no
longer load-bearing anywhere. Note that configuring `Session.serverUrl` —
which the test already did — is not the same thing: the address is still
dialled for real. The trap itself stays documented in
`frontend/doc/architecture.md`, because the binding will go on hiding this
from anyone who does not know.

# Follow-up

- **`account_screen.dart` has a catch-all that would now be slightly
  untrue.** Its `SyncSkipped()` fallthrough reads "Not signed in, so there
  is nothing to sync", which is not what `timedOut` means. Unreachable
  today — only `deliverOnTheWayOut` produces that reason and it has no UI
  caller — so no message was invented for it. Whoever routes exit outcomes
  to a screen brings the wording.
- **`F001` is what makes any of this visible.** Whether the last exit push
  got out is exactly the thing a user currently has no way to know, which
  that task's own description already says.
- **The pull still runs first on the way out.** Accepted, and cheap on a
  device that has been open — but if exit-window measurements ever show it
  eating the budget, the answer is `F040`'s outbox rather than a push-only
  path bolted onto this one.
- **Web is untouched and stays that way.** A closing tab gets what `hidden`
  gives a hidden tab; `U006` owns the rest, and now carries the reasoning.
