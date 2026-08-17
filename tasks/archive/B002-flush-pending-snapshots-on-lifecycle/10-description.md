# Flush pending snapshots on app lifecycle and reconcile at startup

# Abstract

A killed app drops the debounced edit's queue row

# Context

SnapshotQueue keeps pending work in memory and writes a queue row only on
the 5s timer or an explicit flush. flushAll() has no caller in lib/ and
there is no WidgetsBindingObserver, so an app killed inside the debounce
window never queues that version - the note stays correct locally but never
reaches the server.

The startup half cannot be a comparison against the queue, as this task
first assumed: record_snapshots is an outbox and a delivered row is deleted
(U002), so an online device's steady state is no queue rows at all and
"newer than its newest queue row" is true of every note it owns.

# Goal

Register a lifecycle observer that flushes on paused/detached, and recover
at startup whatever a process that ended never got to queue. Record the
process-death case in ADR-0016.

# Acceptance Criteria

- An app moving to paused or detached flushes the snapshot queue before the
  process can be killed.
- A version buffered when the process ended is queued at the next startup,
  rather than waiting for the next edit to that record.
- Startup queues nothing else. A record whose snapshot was already taken,
  and one that arrived from a pull, are both left alone — every version of a
  note is retained, so a spurious re-queue is a visible edit nobody made.
- Both paths are covered by tests.
- ADR-0016 records the process-death case beside the 5s debounce and the
  commit on close.

# Evidence

- architecture-and-drift-review.md A1
- snapshot_queue.dart:121-126
- app.dart:135-188
- ADR-0016
