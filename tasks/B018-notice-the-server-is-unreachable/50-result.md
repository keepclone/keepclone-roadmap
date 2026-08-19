# Result

## Commit

Two repositories, one commit each. The code carries most of the change and
takes the footer; the store names the id without a keyword.

**keepclone**

```
fix(sync): notice a server that cannot be reached, within a tick

A device that lost its route went on showing the cloud-and-checkmark for
over two minutes. `ApiClient` set no request timeout, and a route that
drops packets is not refused but swallowed, so an attempt ran until the
platform gave up on its SYN retries — measured at 2 m 10 s. Nothing
downstream was wrong: a `SyncUnreachable` outcome already sets `isOffline`
and `waiting` already follows from it. The fact could not arrive in time.

Every request is now bounded in the two phases it has: 10 s to the response
headers, where a dead route is the only way to hang and size cannot make it
slow, and 20 s for the body, which is the half a large pull page spends its
time in. One number would have been either too tight for that page or too
loose to notice a dead link in seconds. A bound that expires surfaces as
the nulled-status `ApiException` every other transport failure does, so it
classifies as unreachable rather than as a defect.

The same sentence in the other direction: a debounced edit became an outbox
row that nothing told the status about, so the checkmark stayed wrong until
the next tick published an outcome — up to ten seconds. The queue now
announces a committed row and the module installs a status refresh as its
listener.

Nothing visible changed. The vocabulary the icon speaks is F058's.

Closes B018
```

**keepclone-roadmap**

```
chore(roadmap): record what bounding a request found

The plan's `kIsWeb` widening rested on a `BrowserClient` that no longer
behaves that way, and it said to check before relying on it. B018.
```

## Summary

`B018` is a latency defect at the transport, not a modelling defect, and the
fix is in two places upstream of `SyncStatus`:

1. **`ApiClient` bounds every request**, in the two phases a request has.
   All calls funnel through `_sendRaw`, so the login screen and the account
   screen's Sync button are covered by the same change as the sync loop.
2. **`SnapshotQueue` announces a committed row**, and `SyncModule` installs
   `refreshStatus` as the listener — the one place holding both the queue and
   the tracker.

Nothing in `lib/sync/presentation/` changed, `SyncState`/`SyncRemedy`/
`SyncStatus.from` are untouched, the scheduler's interval is still five
seconds, `_exitPushTimeout` is still two, and no dependency was added.

**One acceptance criterion in `10-description.md` is false as written, and
was not implemented.** It asserts that on the web the two request phases
collapse — "`BrowserClient` completes `send` only after the whole body" — and
that the headers bound therefore widens to 30 s there. In `package:http`
1.6.0 that is not so: `BrowserClient.send` awaits `fetch`, which resolves at
the response headers, and returns a body stream read lazily afterwards. Its
own doc comment states the asymmetry the other way round — *requests* are
buffered, responses are streamed. `30-plan.md` anticipated exactly this and
instructed the executor to read the installed package first and, if it had
become streaming, "drop the conditional and use 10 s everywhere". That is
what was done; the plan and its risk table are corrected in place and
`40-log.md` carries the finding. **The criterion behind that bullet — a slow
but working server is not cut off, because the aggressive half of the bound
applies only where size cannot make it slow — holds on every platform.**

Every other acceptance criterion is met.

## Changes

| File | What it now does |
| --- | --- |
| `frontend/lib/core/network/api_timeouts.dart` *(new)* | The two defaults and why they differ: 10 s to the headers, 20 s for the body. Says both phases exist on the web too, and names the `package:http` version that was read to establish it |
| `frontend/lib/core/network/api_client.dart` | Takes `headersTimeout` and `bodyTimeout` on all three constructors, defaulted from those constants, and applies both inside `_sendRaw`'s existing `try` — so a `TimeoutException` leaves as the same nulled-status `ApiException` as any other transport failure |
| `frontend/lib/sync/data/snapshot_queue.dart` | Gains `onQueuedWith`, installed the way `assembleWith` and `debounceWith` are. Fires after the transaction commits and only for a payload that became a row; still imports nothing from sync's domain |
| `frontend/lib/sync/sync_module.dart` | Installs `refreshStatus` as the queue's listener. Its `deliverOnTheWayOut` doc no longer argues the two-second exit bound from a missing request timeout |
| `frontend/doc/architecture/sync-scheduler.md` | New trap, *"A dropped route hangs for over two minutes unless the request is bounded"*, binding `frontend/lib/core/network/**`: the 2 m 10 s measurement, why the bound is split, why both phases exist on the web, what `.timeout` does and does not abort, and why the failure must stay statusless. The two sentences claiming `ApiClient` sets no request timeout are corrected |
| `frontend/doc/architecture/sync-status.md` | A section on the two facts the status rests on and how each now reaches it within a tick |
| `doc/adr/0021-…-best-effort-delivery.md` | Its 2026-08-10 revision note argued the two-second exit bound *from* the missing request timeout. Reworded: the request now has a bound, this one survives it unchanged, and two seconds is a statement about the window |
| `frontend/test/core/api_client_test.dart` | Three tests under a fake clock (below) |
| `frontend/test/sync/snapshot_queue_test.dart` | Three tests for the hook (below) |
| `frontend/test/sync/sync_module_test.dart` | Two end-to-end tests; `_Fixture` gained a `headersTimeout` knob, and `_FakeServer.gate`'s doc no longer says `ApiClient` has no timeout |

## Tests

`cd frontend && fvm dart format .` — clean.
`cd frontend && fvm flutter analyze` — **No issues found!**
`cd frontend && fvm flutter test` — **1049 tests, all passed**.

New coverage:

| Test | What would break it |
| --- | --- |
| `a server that never answers is unreachable at the headers bound` | the headers bound missing, or firing at the wrong time — asserts nothing has thrown at 9 s and an `ApiException` with a null `statusCode` has by 11 s |
| `a body that stalls is bounded on its own` | one merged bound: proves the request survives past the headers budget once the answer has started arriving, then fails at the body budget |
| `an authenticated client carries the bounds it was built with` | the two budgets forwarded the wrong way round through a constructor — distinct values, stalled in the phase the short one governs |
| `a committed row is announced once` | the hook not firing, or firing per record marked dirty rather than per row written |
| `a flush that writes nothing announces nothing` | announcing on an untouched note or a deleted one, which would spend a status read on an outbox that has not moved |
| `the debounce firing on its own announces the row too` | wiring the hook to the explicit flush only — the debounce path is the reported case, where nobody is around to ask for a refresh |
| `a server that never answers is reported offline, not waited on` | **the regression this task exists to prevent.** A gate that never opens plus a 20 ms bound: `syncNow()` returns `SyncUnreachable` and `status.isOffline` is true |
| `an edit reaching the outbox is counted without waiting for a tick` | `pendingChanges` moving only on an outcome — asserts the count moves with no request having been made |

The first three run under `fakeAsync` against the shipped constants, so they
prove the real numbers and cost no wall-clock time. Nothing touches a
network.

Not run, and not in this task's gate: `backend/./gradlew test` (nothing on
that side is touched), `tool/smoke_test.py` and `tool/golden_path_check.py`
(no schema column and no golden-path step changed).

## Documentation

Updated: `sync-scheduler.md` (the trap, and both false sentences),
`sync-status.md` (how long a fact takes to arrive), `ADR-0021`'s revision
note, and the doc comments on `ApiClient`, `SnapshotQueue.onQueuedWith` and
`SyncModule.deliverOnTheWayOut`.

Deliberately left alone: everything `F058` is about. `sync-status.md`'s
"Three states … 'Syncing now' is not among them" and `sync_status.dart`'s
matching comment both still say what this build does; revising them is
`F058`'s, under an ADR, and doing it here would have collided.

No new ADR. The split bound is a plan decision inside a settled frame, not a
decision whose reach outlives this task; what it does change in `ADR-0021`
is a premise that had gone stale, which the revision note now states.

## Follow-up

- **The 20 s body bound is unmeasured.** Nobody has timed a first pull page
  over a slow mobile connection. A cut-off pull reports as unreachable and
  retries on the next tick, so it degrades to a slow loop rather than to
  data loss — but if it shows up in use, it is one constant.
- **A timed-out request leaves its socket open.** `.timeout` abandons the
  future; it does not abort the transport. Accepted and written down —
  closing the shared `http.Client` would abort every other call in flight.
  `package:http` 1.6.0 does carry an `Abortable` request mixin that
  `BrowserClient` honours; whether `IOClient` does, and whether it is worth
  a request type of our own, is a separate question nobody is blocked on.
- **`F058` inherits the visible half**, including that there is no sync
  indicator in the editor, so while a note is open there is nothing to read.
