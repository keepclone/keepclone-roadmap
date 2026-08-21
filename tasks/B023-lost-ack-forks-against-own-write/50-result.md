# Result

## Commit

```
fix(sync): settle a push whose ack never came back

A device that did not hear its ack has no sequence to skip and no
sequence to drop, so its own version comes back on the next read
looking like anybody else's. It applied it, the record's head moved
to it, and the queued row that produced it still named the version
before it as its parent — which the outbox gate reads as a fork. One
lost packet, and the user was handed a conflict copy of their own
text on behalf of a second device that does not exist.

A client_change_id is minted on the device and unique to the account,
so one arriving from the server is the same proof an ack carries by
another route. Both read paths now retire the row it names before
anything is applied, and the echo itself is not applied — it is what
the domain tables already hold. Written on the change id rather than
on the record's head so a chain of edits retires whole.

Nothing is dropped before it is known delivered: a push that stored
nothing still leaves its row queued.

Closes B023
```

## Summary

`SyncEngine` gained one step, `_retireDelivered`, called from `_pullAll`
before the activity report and from `_fetchAndApply`. For each arriving
snapshot whose `clientChangeId` matches an outbox row, it does what the ack
would have done — `forgetDelivered`, `_rememberVersion`, `discardSuperseded`,
in that order — and drops the snapshot from what gets applied.

The fork rule is untouched. This removes the row before the gate reasons
about it rather than teaching the gate a third exemption, which is what the
plan settled and what makes the two-deep chain case work: only the newer of
two lost-ack versions is the head, so a rule written on the head could not
retire the older row.

**One behaviour changed beyond the bug.** A stored-but-unacked row is no
longer resent. `_flush` reads before it writes and no client path pushes
without pulling first, so the echo always arrives before the next push. The
`U002` guarantee it rested on is intact — the row is dropped only once the
account has named it back — and the server's idempotency is still contracted
(`doc/architecture/wire-contract.md`), this build just stops relying on it.

## Changes

| file | what it now does |
| --- | --- |
| `frontend/lib/sync/domain/sync_engine.dart` | `_retireDelivered` and `_retire`; both read paths run them before anything is applied or reported |
| `frontend/lib/sync/data/sync_repository.dart` | `outboxRowsWithChangeIds` — one query per page, held rows included; `forgetDelivered`'s doc no longer claims the ack is the only proof |
| `frontend/test/sync/sync_engine_test.dart` | `queueLocalSnapshot` takes a `parentChangeId` and returns the change id; `payloadOf` lifted out of the fake; the fake gained `loseNextRequest` and `failNextPull`; six cases added or rewritten |
| `frontend/doc/architecture/outbox.md` | the sentence that promised a deduplicated resend is corrected, and the trap *An ack you never heard still has to retire the row* is beside it |
| `doc/architecture/sync-loop.md` | "Echo suppression, and convergence" now names both ways a device recognises its own write |

## Tests

```
cd frontend && fvm dart format .        # clean
cd frontend && fvm flutter analyze      # No issues found!
cd frontend && fvm flutter test         # 1403 passed, 1 skipped
```

The skip is `test/integration/live_backend_sync_test.dart`, which skips
itself when no backend is reachable. Not run against a stack: the plan lists
it as a by-hand check and this change is entirely client-side, in a path the
`_FakeServer` already models faithfully (it dedupes on `clientChangeId` and
allocates sequences the way the real one does).

New and rewritten cases, all in `test/sync/sync_engine_test.dart`:

| test | what it pins |
| --- | --- |
| `a lost ack does not fork a linear edit against its own write` | the bug: a non-root edit, a push that stores then throws, one note afterwards |
| `a chain of edits whose ack was lost retires whole` | two rows, both retired, no copy |
| `a delivered row is retired when its version arrives by a fetch` | the `records:fetch` path, with the pull cut off so only the fetch can be the cause |
| `a push whose ack was lost is settled by its own version` | rewritten: one push, one record, empty outbox |
| `a push that never arrived leaves its row queued` | `U002` — nothing is dropped before it is known delivered |
| `a version this device did not push retires nothing` | the change id is the proof; a sibling's version of the same record settles nothing |
| `a lost ack coming back is not a download either` | the icon stays settled, which is why the step runs before the activity report |

The existing fork tests in `outbox_gate_test.dart` and in
`sync_engine_test.dart`'s `a concurrent edit forks, and both sides are kept`
were not touched and still pass — a genuine fork still resolves to
keep-both.

## Documentation

Updated: `frontend/doc/architecture/outbox.md` (the resend sentence was
wrong, plus the new trap) and `doc/architecture/sync-loop.md`.

Left alone deliberately: no ADR changed. ADR-0027 §2's two exemptions are
untouched — this takes the row out of the outbox before the rule is applied.
ADR-0012's contiguity claims describe the acked path and stay exactly true.
`doc/architecture/wire-contract.md`'s replay trap still describes what the
server owes any client, including ones that do replay.

## Follow-up

- `_pullAll` re-applies a record the prioritised fetch has just applied when
  the cursor scan meets it again. Pre-existing and unchanged here — it is
  what `_reportInboundFork`'s comment already notes — but it is the same
  shape of "own write met twice" and would be worth a task.
- The engine test's `this device's own writes coming back are not a
  download` stages a push that lands contiguously, so its cursor skips the
  echo and nothing comes back at all; its comment claims otherwise. Harmless
  and out of scope, but the case it describes is now the new test beside it.
