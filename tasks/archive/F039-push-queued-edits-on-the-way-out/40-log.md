# Execution log — F039

## 2026-08-10 — agent — start

Re-read `00-meta.yml`, `10-description.md`, `20-prompt.md`, `30-plan.md`,
and the four files the plan names. Dependencies `T002` and `B002` are both
`done`, and the seam they left is intact: `app.dart:104` still passes
`snapshotQueue.flushAll` to `OnLeavingForeground`.

The plan looks executable as written. No changes to it before starting.

Next: `SyncSkipReason.timedOut`, then `SyncModule.deliverOnTheWayOut()`.

## 2026-08-10 — agent — implementation

Built as planned, no deviation. `SyncSkipReason.timedOut`,
`SyncModule.deliverOnTheWayOut()` (flush, then `syncNow()` under a 2s
timeout), and one line in `app.dart`.

**`account_screen.dart` was left alone, deliberately.** Its `_reportOf`
switch has a catch-all `SyncSkipped()` reading "Not signed in, so there is
nothing to sync", which is not what `timedOut` means. It is unreachable
today — only `deliverOnTheWayOut` produces that reason and it has no UI
caller — and writing a message for a state nothing can reach is a guess. If
`F001` ever routes exit outcomes to a screen, it brings its own wording.

## 2026-08-10 — agent — a widget test that suddenly had a reason to reach
the network

`app_test.dart` signs in with a real session, so the moment the lifecycle
callback started asking for a push, driving the app to `hidden` runs the
whole engine — and `App` builds its `AuthModule` internally with no
injectable client factory, so a test cannot fake the transport there. The
server address is `http://10.0.2.2:8080`, which on a dev box or CI is a
non-routable address: a connect attempt would hang on SYN retries, not fail
fast.

Checked rather than assumed, by running the suite. It passes in ~4s and
never touches a socket, because `TestWidgetsFlutterBinding` installs an
`HttpOverrides` whose client answers 400 to every request. So the flush
fails fast against a fake 400 and publishes `SyncFailed`.

That is worth writing down, because it is invisible and load-bearing:
recorded in `frontend/doc/architecture.md`'s "things that bit us". The
consequence for this task is that the app-level test can only assert
*that* an attempt reached the scheduler, never what it did — so what it
does is tested in `test/sync/sync_module_test.dart`, where the transport is
injected.

## 2026-08-10 — agent — validation

`fvm flutter analyze`: no issues. `fvm flutter test`: 287 passed, 8 skipped
(the live-backend suite, absent a backend). Those 8 were then run against a
real one (`cd backend && docker compose up -d`) and pass, so the push path
is covered end to end; the whole suite with it running is **295 passing,
none skipped**.

Three mutation checks, each confirming the new tests bite:

- reverting `app.dart` to `onLeaving: snapshotQueue.flushAll` → the app-level
  wiring test fails;
- removing `flushAll()` from `deliverOnTheWayOut` → 5 of the 5 new module
  tests fail;
- removing the `.timeout(...)` → "a server that never answers" hangs and
  dies at the 30-second test timeout, which is exactly what it would do to a
  desktop window.

Docs updated: an ADR-0021 revision (the two exits differ in kind; one
waits), and `frontend/doc/architecture.md` in the three places that said
this half was not built. `doc/architecture.md` needed no change — it already
described the decision, and the decision is now true.

Next: `50-result.md`, then `status: review`.

## 2026-08-10 — agent — reopened: fix the network hazard, do not just note it

User, on the entry above: *"we should fix that instead of only noting it.
Tests should be able to configure the url."* Correct, and documenting a trap
while leaving it armed was the wrong call. Back to `in-progress`.

The URL was already configurable — the app-level test sets
`Session.serverUrl` — so that was not the gap. What was missing is a
transport seam: a configured address is still dialled for real. And the seam
already half-existed. `AuthModule` takes an `AuthenticatedApiClientFactory`
whose doc says it is there "so a test can supply the transport without also
having to re-supply the hook"; `App` simply did not expose it.

So: `App` gains an optional `createApiClient`, forwarded to `AuthModule`
(whose parameter became nullable-with-fallback so `null` means "the real
one"). Because every authenticated client in the app is built through
`AuthModule`, that one seam covers the account API and sync together, and
the factory is handed the revocation hook rather than installing it — a
faked transport still runs the real reaction to a refused token.

**One pre-existing test broke, for a good reason.** B002's "leaving the
foreground queues what is still buffered" asserted that a queue row exists
after `hidden`. With a fake server that actually answers, the exit now
delivers and `forgetDelivered` removes the row on the ack — so the
assertion found an empty table. It had been passing only because the push
failed against the binding's 400.

That is the two tests' intents separating rather than a regression, so they
were separated: B002's now sets `server.statusCode = 503` first, which makes
it say what it always meant — *durability does not depend on delivery* —
while the new test covers delivery end to end. Both were mutation-checked
again, and the seam itself was too: making `App` ignore `createApiClient`
fails the delivery test, which is what proves the test is not quietly back
on the binding's 400.

`fvm flutter analyze` clean; `fvm flutter test` 287 passed, 8 skipped.
