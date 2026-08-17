# Notice the server is unreachable instead of looking synced

# Abstract

A device that loses the connection goes on saying everything is synced for
over two minutes

# Context

`F001` decided what a device says about sync and built the value every
surface reads. Being offline is one of the states it models: `isOffline`
rides on `SyncStatus`, it renders as `waiting` rather than `attention`
while the last success is recent, and it escalates to `attention` after 24
hours (`frontend/doc/architecture/sync-status.md:63-69`). None of that is
in question here — the model is right and this task does not change it.

What is missing is the *fact* reaching it in time. `SyncStatus.isOffline`
is set from one place: a `SyncUnreachable` outcome
(`sync_status_tracker.dart:126-143`). That outcome exists only once an
attempt has failed, and nothing bounds how long an attempt may take —
`ApiClient` sets no request timeout (`api_client.dart:154-181`), a fact
`ADR-0021:117-122` and `sync_module.dart:261-267` both already write down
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

**How loud offline should be is a second question, and it is open.**
Today `waiting` and `synced` differ by a glyph — `cloud_upload_outlined`
versus `cloud_done_outlined`, both drawn in `onSurfaceVariant`
(`sync_status_icon.dart:57-70`) — with the sentence only on the tooltip
and the semantics label. That was `F001`'s deliberate choice: offline is
quiet because it is a normal state in an offline-first app. Whether it
stays that quiet once it is honest is worth deciding rather than
inheriting, and it is the fork below.

# Goal

A device that cannot reach its server says so within one sync tick rather
than after the platform's connect timeout, and goes on saying it until it
can reach the server again.

# Acceptance Criteria

- A flush attempt against an address that silently drops packets fails
  within a bounded, configurable window rather than running to the
  platform's connect timeout.
- With the server unreachable, the sync surface reports it no later than
  one tick after the bound expires — seconds, not minutes.
- The bound is injectable, so a test proves it without waiting it out and
  without touching a network.
- A slow but working server is not cut off: the bound is chosen against
  what a first pull over a phone connection actually costs, and the task
  says what that number is and why.
- Recovery needs no user action: the tick that reaches the server again
  clears the state, on the same loop.
- Nothing already decided is undone — offline stays `waiting` while the
  last success is recent and still escalates to `attention` at 24 hours
  (`sync-status.md:63-69`), and the outbox keeps its rows either way.
- Whatever bound is chosen applies to every authenticated call through
  `ApiClient`, not to the sync loop alone: the login screen and the
  account screen's Sync button hang on the same code path.
- Answering the fork below either produces the visible change or records
  why the quiet glyph is still the right answer.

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
  `doc/adr/0021-foreground-sync-and-best-effort-delivery.md:117-122` —
  the missing request timeout, already written down, bounded only for the
  exit push.
- Measured 2026-08-16 on the dev box: `curl` to a blackholed RFC1918
  address took **2 m 10 s** to fail (six SYN retries, the Linux default
  and Android's).

# Findings

**No roadmap task covers this.** `F001` (done) built the status model and
renders facts; it never asked how long a fact takes to arrive. `F039`
(done) is the only place the missing timeout is recorded, and it bounded
the exit push while deliberately leaving `ApiClient` alone. `F034` (live
delivery) and `F040` (background outbox) are about delivery mechanism, not
about noticing a dead link.

**`SyncStatus` needs no new state.** The three states, the severity and
the remedy all already cover offline. What changes is when
`lastAttemptUnreachable` becomes true, which is upstream of all of it.

**The sync icon is mounted in exactly one place**, the notes-list app bar
(`notes_list_screen.dart:160`). There is no sync indicator in the editor,
so while a note is open there is nothing to read.

# Open Questions

- **Which remedy.** Three, and they compose:
  1. *A request timeout in `ApiClient`* — smallest, no new dependency, and
     it makes every failure path honest within one tick rather than this
     loop alone. This is the recommendation and probably wants separate
     connect and total budgets.
  2. *Give offline its own visible state* — a distinct glyph and colour,
     so "cannot reach the server" does not look like "sending". Touches
     the three-state model `F001` argued for, so it is a decision, not a
     glyph swap.
  3. *A connectivity listener* (`connectivity_plus`) — flips instantly
     when the interface drops, but answers "is there an interface", not
     "can I reach *your* server". On a VPN those differ, which is exactly
     the reported case. Probably not worth the dependency.
- **What the bound should be.** Unknown until someone measures a first
  pull over a phone connection against a real account.
- **One reported symptom is not yet explained.** The user also saw the
  checkmark persist after editing a note. By the code it should not: the
  five-second snapshot debounce writes an outbox row,
  `pendingChangeCount` counts it and `_stateOf` returns `waiting` at
  `pendingChanges > 0` regardless of connectivity. Either the observation
  was inside that window, or there is a second defect here. Worth
  reproducing before the task is prepared, because a second defect would
  change its shape.
