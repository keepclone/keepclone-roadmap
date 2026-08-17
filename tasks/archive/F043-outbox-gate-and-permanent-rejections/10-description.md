# Gate the outbox: hold rows with a typed reason, drain the rest

# Abstract

One permanently rejected snapshot wedges all outgoing sync

# Context

`SyncEngine._pushQueued` sends the whole queue in one request; the server
processes it atomically and bean validation rejects the whole request. So
a snapshot the server will never accept — the 1 MiB cap T003 added is the
first reachable case, any future assembly bug is the next — throws before
`forgetDelivered`, and the identical batch replays on every five-second
tick, forever. `SyncScheduler._classify` has no permanent-vs-temporary
axis, so it reports the loop as a generic defect each time. Latent today
(nothing in the app can build an oversized record), but it is the failure
mode every outbound bug funnels into, with no recovery path.

ADR-0028 answers it on both sides of the wire. The server stops refusing
whole requests: it groups a batch by `recordId`, rejects a group whole if
any snapshot in it is invalid, stores every other group, and names what it
refused — so containment no longer depends on the client behaving well.
Two guarantees that were previously true only by implementation are
written down with it (ADR-0012): batch order becomes seq order, and a push
is atomic **per record**, which is what keeps a version chain from being
half stored.

Two more callers need the same seam: B010 holds forked rows, and ADR-0024
§2 requires rows for an inbound-held record not be pushed. ADR-0028
decides all three are one mechanism — a gate that releases a row or holds
it with a typed reason — and that the outbox becomes one table with a row
status, extending U002's delete-on-ack outbox.

# Goal

Implement ADR-0028 on both sides: the server rejects a record's group
rather than the request, and the client gates its outbox — holding rows
with `conflict` / `rejected-permanently` / `frozen-by-inbound-hold`, and
recovering through supersede-by-next-edit.

# Acceptance Criteria

## Server

- A push groups its snapshots by `recordId`. A group with any invalid
  snapshot is rejected whole; every other group is stored.
- The response is 200 with a `rejected` list naming each refused group's
  `clientChangeId`s and the reason; `seq_by_client_change_id`,
  `first_seq` and `last_seq` describe the stored groups only.
- Snapshot validation moves from `@Valid` at the binding edge into the
  service, and is covered directly by tests.
- **A batch of several records where one record's snapshots are invalid:
  that record's group is absent from the log and named in `rejected`,
  every other record is stored, and a sibling's pull sees exactly the
  stored ones.** This is the case the whole decision exists for.
- **A multi-snapshot batch receives sequences in request order** — the
  guarantee ADR-0012 now states and nothing previously pinned.
- A record whose group is rejected keeps its *whole* chain out of the
  log, including snapshots of that record that would validate on their
  own.
- A replayed push still stores nothing new and consumes no sequence,
  including when the replay mixes stored and previously-rejected groups.

## Client

- The outbox table carries a status; `queued` rows behave exactly as
  U002 decided, held rows leave every batch.
- The scheduler classifies permanent (4xx content rejections) apart from
  temporary (unreachable, 5xx, 429); temporary behavior is unchanged.
- Rows named in `rejected` are held with `rejected-permanently`;
  `forgetDelivered` removes only acknowledged rows, never the rejected
  ones.
- B010's fork check runs at this gate; a record held by B003 has its
  rows held with `frozen-by-inbound-hold`.
- A held row is discarded automatically once a newer row for the same
  record is delivered (supersede rule); retry re-assembles from the
  domain tables; report detail carries record id, kind, reason, error
  type — never the payload.
- Held depth and reasons are readable state for F001.
- `resumeScheduled` isolates per row: one bad marker no longer aborts
  recovery of the rest.
- Tests: a partially-rejected push holds only the named rows and delivers
  the rest; each reason holds; supersede discards; a 426 stops sync
  without blaming a row.
- `fvm flutter analyze` clean, `fvm flutter test` green, backend suite
  green.

# Evidence

- `doc/adr/0028-outbox-gate.md` — the decision, argued 2026-08-09.
- `doc/adr/0012-blind-append-only-log.md` — the push guarantees it states,
  and the 2026-08-09 revision that changed the size-ceiling wording.
- `frontend/lib/sync/domain/sync_engine.dart:134-140` — whole-queue push,
  throw before `forgetDelivered`.
- `frontend/lib/sync/domain/sync_scheduler.dart:178-184` — the classifier
  missing the permanent axis.
- `doc/roadmap/tasks/T003-cap-snapshot-content-size/50-result.md` — the
  follow-up that first recorded the wedge.
- `backend/.../sync/SyncService.kt:40-67` — the `@Transactional` push loop
  that preserves request order today, untested and unstated.
- `backend/.../sync/dto/SyncDtos.kt:78` — `List<@Valid SnapshotDto>`, the
  binding-edge validation that has to move.
- `backend/.../config/ApiExceptionHandler.kt:36-41` — the 400 path that
  a partial rejection replaces for push.
