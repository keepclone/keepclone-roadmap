# Let the server refuse a push that raced another device

# Abstract

A correct client can still overwrite a version it never saw

# Context

`B010` built the outbox gate: a queued row whose parent is neither one of
this device's own queued change ids nor the record's head is a fork, and it
is resolved before it leaves the device (ADR-0027). The gate reads the head
that the pull immediately before it established.

**Between that read and the push landing, another device can push.** One
network round trip is all it takes:

```text
D2: pull            -> head is a
                        D1: push v2 (parent a)   <- lands in this gap
D2: gate: parent a == head a, fine
D2: push v3 (parent a)                           <- stale, and D2 obeyed
                                                    every rule it has
```

The server appends v3, it becomes the record's newest version, and v2's text
is overwritten on every device. Nothing on this account is broken and nothing
is malicious; two pushes simply interleaved with a pull.

This is the gap a compare-and-swap normally closes. The server cannot close
it on the payload's `parent_change_id`, because that field is inside the
ciphertext and the server never reads content (ADR-0001). It does not have
to: `seq` is the server's **own** plaintext column, and "the newest version
of this record is seq N" is a fact it already holds.

So the client can say which version it believes it is superseding, and the
server can check that claim without learning anything it did not already
know — the device's pull cursor already tells it roughly the same thing.

The consequence is not only the closed race. Today the client-side gate is a
courtesy the writer extends; with this check it becomes a rule the account
enforces, and the inbound anomaly `SyncEngine._reportInboundFork` logs stops
being something a compliant client can produce. That is what lets ADR-0027
§2's promise — that `F013` recovers the overwritten side — be retired rather
than built.

# Goal

Make a push name the version it expects to supersede, and let the server
refuse a record's group when that is not the record's newest version. A
refusal routes into the resolution that already exists: pull, re-gate, keep
both.

# Acceptance Criteria

- A push names, per record, the `seq` it expects that record's newest
  version to be, and names its absence for a record's first version.
- The server refuses a record's group when the expectation does not match,
  through the existing per-snapshot rejection channel and a reason code of
  its own; every other record in the batch is stored.
- The check runs under the advisory lock the push already takes, so two
  pushes racing each other cannot both succeed.
- A refused record is not lost: the client pulls, re-gates, and the row goes
  out or becomes a conflict copy through the existing path.
- A device that pushes a chain of its own queued rows for one record still
  succeeds in one batch.
- The refusal is not a permanent rejection: it must not land the row in
  `rejectedPermanently`, which is for rows the server will never accept.
- Version negotiation covers the new field, so a client that predates it is
  answered predictably rather than refused everything (`F044`).
- `SyncEngine._reportInboundFork` keeps firing, and its message says what an
  occurrence now means: a client that pushed without the check.
- ADR-0027 revised: §2's "the overwritten side is recoverable from retained
  history, which is F013's job" is retired, and the enforced gate recorded.
- `cd backend && ./gradlew test` green; `fvm flutter analyze` clean and
  `fvm flutter test` green.

# Evidence

- `doc/adr/0027-fork-detection-and-resolution.md` §2 — the gate, the
  symmetric inbound check, and the promise this task retires.
- `frontend/lib/sync/domain/sync_engine.dart` — `_gate`, `_pushQueued` and
  `_reportInboundFork`, which is the only thing that happens today.
- `backend/src/main/kotlin/com/keepclone/backend/sync/SyncService.kt` `push`
  — where the check belongs, and the advisory lock it already takes.
- `backend/src/main/kotlin/com/keepclone/backend/sync/dto/SyncDtos.kt` —
  `PushRequest` carries snapshots and nothing else; the rejection channel
  and its reason codes already exist.
- `doc/design-notes/2026-08-20-one-conflict-algorithm.md` — why this is the
  fix rather than a fourth resolution path.
