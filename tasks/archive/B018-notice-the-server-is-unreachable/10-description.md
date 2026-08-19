# Notice the server is unreachable instead of looking synced

# Abstract

A device that loses the connection goes on saying everything is synced for
over two minutes

# Context

`F001` decided what a device says about sync and built the value every
surface reads. Being offline is one of the states it models: `isOffline`
rides on `SyncStatus`, it renders as `waiting` rather than `attention`
while the last success is recent, and it escalates to `attention` after 24
hours (`frontend/doc/architecture/sync-status.md:63-69`).

What is missing is the *fact* reaching it in time. `SyncStatus.isOffline`
is set from one place: a `SyncUnreachable` outcome
(`sync_status_tracker.dart:126-143`). That outcome exists only once an
attempt has failed, and nothing bounds how long an attempt may take —
`ApiClient` sets no request timeout (`api_client.dart:154-181`), a fact
`ADR-0021:173-183` and `sync_module.dart:261-267` both already write down
while bounding a different path, the exit push.

Against a server whose address stops being routable — the ordinary case
for a self-hosted backend reached over a VPN — the connection is not
refused, it is dropped. The attempt then runs until the kernel gives up on
its SYN retries, which is where the two minutes come from. While it does,
the five-second loop degenerates: `SyncScheduler._tick` finds a flush
in flight and publishes `SyncSkipped(alreadyRunning)`
(`sync_scheduler.dart:168-172`), the tracker re-reads the database and
republishes a status that is unchanged, and the app bar goes on showing
`cloud_done_outlined` under "Everything is synced".

So the loop cannot answer faster than the transport does, and the
five-second tick a user reasonably reads as "it checks every five seconds"
promises something the stack cannot deliver.

This is a latency defect at the transport, not a modelling defect: once
the first `SyncUnreachable` finally lands, the state is correct and stays
correct — only a `SyncCompleted` clears `_offline`, and every subsequent
attempt hangs the same way.

**The second reported symptom is the same defect in the other direction.**
A note edited while the app looks synced keeps the checkmark for up to ten
seconds: the snapshot debounce holds the edit for five
(`snapshot_queue.dart:63`), and the status is only re-read when an attempt
publishes an outcome, so the row waits for the next tick to be counted.
Both halves of this task are the same sentence — *a fact the status
depends on has to reach it within one tick* — and neither is about how the
status is rendered.

**How the app says all this is `F058`**, not this task. The vocabulary the
icon speaks — a glyph of its own for offline, downloading and uploading as
states, the escalation over time, and a screen that says what the impact
is — was designed in the session that prepared this one and moved out of
it. This task changes nothing visible except that the existing states
become honest sooner.

# Goal

Both facts the sync surface rests on arrive within one tick: that the
server cannot be reached, and that an edit is queued. Nothing about how
they are rendered changes here.

# Acceptance Criteria

- A flush attempt against an address that silently drops packets fails
  within a bounded, configurable window rather than running to the
  platform's connect timeout.
- With the server unreachable, the sync surface reports it no later than
  one tick after the bound expires — seconds, not minutes.
- The bound is injectable, so a test proves it without waiting it out and
  without touching a network.
- A slow but working server is not cut off: the bound is split so that the
  aggressive half applies only where size cannot make it slow. 10 s to the
  response headers — connect, TLS, request, server first byte — and 20 s
  for the body, which is the half a large page spends its time in. On web
  the two collapse, because `BrowserClient` completes `send` only after the
  whole body, so the headers bound widens to 30 s there.
- Whatever bound is chosen applies to every call through `ApiClient`, not
  to the sync loop alone: the login screen and the account screen's Sync
  button hang on the same code path.
- Recovery needs no user action: the tick that reaches the server again
  clears the state, on the same loop.
- An edit that lands in the outbox is counted by the status without waiting
  for the next tick's outcome, so the checkmark stops being wrong for the
  five seconds after the debounce fires.
- Nothing already decided is undone — offline stays `waiting` while the
  last success is recent and still escalates to `attention` at 24 hours
  (`sync-status.md:63-69`), and the outbox keeps its rows either way.
- No glyph, colour, sentence or navigation target changes. That is `F058`.

# Evidence

- User report, 2026-08-16: backend reached over a VPN by private IP; with
  the VPN off "the app would tell me that sync is currently not active
  (maybe not immediately, but latest after the 5s timer)". Observed
  instead: the app bar keeps the cloud-with-a-checkmark.
- `frontend/lib/core/network/api_client.dart:154-181` — `_sendRaw` awaits
  `_httpClient.send` with no timeout; every transport failure becomes an
  `ApiException` with a null status, which is what `classifySyncFailure`
  reads as unreachable (`sync_failure.dart:53-66`).
- `frontend/lib/sync/domain/sync_scheduler.dart:168-172` — a tick during
  an in-flight flush publishes `SyncSkipped(alreadyRunning)` and returns.
- `frontend/lib/sync/domain/sync_status_tracker.dart:126-143` — only
  `SyncUnreachable` sets `_offline`; a skip changes no flag, so the
  re-read republishes the same status.
- `frontend/lib/sync/domain/sync_status.dart:231-249` — `waiting` is
  reached from `pendingChanges > 0` or `lastAttemptUnreachable`, so the
  status is honest the moment the fact arrives.
- `frontend/lib/sync/sync_module.dart:261-267` and
  `doc/adr/0021-foreground-sync-and-best-effort-delivery.md:173-183` —
  the missing request timeout, already written down, bounded only for the
  exit push.
- Measured 2026-08-16 on the dev box: `curl` to a blackholed RFC1918
  address took **2 m 10 s** to fail (six SYN retries, the Linux default
  and Android's).
- `frontend/lib/sync/data/snapshot_queue.dart:63,123-138` and
  `frontend/lib/sync/data/sync_repository.dart:203-207` — the debounce is
  five seconds and `pendingChangeCount` reads the outbox, so an edit is
  uncounted for the debounce window and then until the next outcome.

# Findings

**No roadmap task covers this.** `F001` (done) built the status model and
renders facts; it never asked how long a fact takes to arrive. `F039`
(done) is the only place the missing timeout is recorded, and it bounded
the exit push while deliberately leaving `ApiClient` alone. `F034` (live
delivery) and `F040` (background outbox) are about delivery mechanism, not
about noticing a dead link.

**`SyncStatus` needs no new state for this task.** What changes is when
`lastAttemptUnreachable` becomes true and when a queued edit is counted,
both upstream of the model. The states themselves are `F058`'s.

**The second symptom is not a second defect.** A skipped tick *is* an
outcome and does re-read the database (`sync_status_tracker.dart:126-149`),
so the ceiling is debounce plus tick, about ten seconds — which matches
"maybe not immediately" and misses the reporter's expectation of five.

**The sync icon is mounted in exactly one place**, the notes-list app bar
(`notes_list_screen.dart:169`). There is no sync indicator in the editor,
so while a note is open there is nothing to read. `F058` inherits that.

# Decisions

Settled with the maintainer on 2026-08-19; the fork this task carried is
closed and what it opened is `F058`.

- **The remedy is the transport bound, and only that.** A connectivity
  listener (`connectivity_plus`) was rejected: it answers "is there an
  interface", not "can I reach *your* server", and on a VPN those differ,
  which is exactly the reported case.
- **The bound is split, not single.** One number cannot be both aggressive
  enough to notice a dead route in seconds and generous enough not to cut
  off a large page over a phone connection; the two phases of a request
  fail for different reasons, so they get different budgets.
- **The visible vocabulary moved to `F058`**, together with the finding
  that drove it: a checkmark shown while an attempt is running is false
  information, which is why "syncing now" stops being deliberately absent.
  `frontend/doc/architecture/sync-status.md` and `sync_status.dart:9-28`
  both state the opposite today and are `F058`'s to revise, under an ADR.
