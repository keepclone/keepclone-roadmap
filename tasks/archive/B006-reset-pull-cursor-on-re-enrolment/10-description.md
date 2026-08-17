# Reset the pull cursor when re-enrolling into the same account

# Abstract

A returning device keeps notes the account deleted

# Context

enrol() clears local data only when the account id differs, so re-enrolling
into the same account keeps the sync_cursor row. Meanwhile the server
deleted that device row, so collectTombstones no longer counts its cursor
and may have dropped tombstones the device never pulled - it keeps deleted
notes with no code path that will ever correct it.

Re-reading the log is not free of consequence, though. SyncEngine pulls
before it pushes and applyRemote overwrites blindly, so a device carrying an
undelivered snapshot would have the tables that snapshot was assembled from
rewritten underneath it, then push the newer version and - through the
contiguous-cursor skip - never apply its own write. That is the divergence
ADR-0027 closes, reaching the device from the inbound side rather than
through a fork, so B010 does not catch it: the queued row's parent is the
head, and it passes the outbox gate untouched.

That case is F012's, which reconciles undelivered edits against a fresh pull
and already depends on this task. So this task resets the cursor where doing
so is safe and leaves the position alone where it is not.

# Goal

Reset the cursor and re-pull (bootstrap is idempotent) when enrolment
follows a lost session and this device owes the account nothing.

# Acceptance Criteria

- Enrolling into the same account after a lost session resets the sync
  cursor and re-pulls, when nothing is queued or scheduled locally.
- A device that still owes the account work keeps its position, so a
  re-read never rewinds the tables an undelivered snapshot is assembled
  from.
- An ordinary restart does not clobber the cursor.
- A first enrolment and a re-enrolment after loss are distinguished.
- The mechanism is recorded in ADR-0003's revisions, together with the
  exception and the task that lifts it, and exercised in
  test/integration/live_backend_sync_test.dart.

# Evidence

- architecture-and-drift-review.md A5
- auth_service.dart:118-149
- SyncService.kt:196-202
- ADR-0003:32-41
- ADR-0027 "The defect this closes" - the same divergence, inbound
- F012 - owns the undelivered-work case and lifts the exception
