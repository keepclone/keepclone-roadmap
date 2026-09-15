# Hold a closing tab for a picture whose bytes have not reached the server

# Abstract

A picture attached online and cut off mid-upload closes with no question

# Context

`F091` holds a closing browser tab on `SyncStatus.hasUndeliveredWork`,
which is `pendingChanges > 0 || activity == uploading`. Attachment bytes
have no outbox row (ADR-0014, `F085`: they travel on their own loop), so
the predicate cannot see them. Attaching dirties the note, so the outbox
row covers the picture until the row is flushed; the unasked window opens
after the row went and before the bytes did.

On a healthy link that window is the sub-second race before the transfer
pass reports `uploading`. It widens to about a minute while a pass is
still downloading a backlog, and it is **indefinite when the upload was
cut**: offline mid-upload or a server error sets `uploadsStopped`, the
activity reports idle, and the note row is already delivered. Attach
online, lose the link, close the tab: no question, and the picture waits
for the next visit. `frontend/doc/architecture/outbox.md` names this as
the accepted limit; this task closes it.

What is not usable as it stands, from the review of `F091`:
- `SyncModule.pendingUploads` is current only while something listens
  (a picture tile), so its value at `beforeunload` is stale unless a
  picture is on screen, and its query counts too-large and unnamed blobs
  that are not undelivered work.
- `pendingUploadCount()` is the right fact and is two awaited queries,
  unusable in a synchronous handler.

So the fix is a fact kept current for the app's life, a permanent
listener or a tracker fact, ORed into `hasUndeliveredWork`, with a
revision note on ADR-0032 (its 2026-09-14 revision keeps a too-large
picture off the status axis; a named-pending count moves at the cadence
of `pendingChanges`, which that record allows).

# Goal

A tab with a picture whose bytes have not reached the server asks before
it closes, the way one with a queued edit does.

# Acceptance Criteria

- `hasUndeliveredWork` is true while a named attachment of a delivered
  note has not been uploaded, including after an upload was cut, and
  false for a too-large or unnamed blob.
- The fact is current without a picture on screen, and the status value
  does not republish once per picture.
- ADR-0032 carries a dated revision saying bytes joined the predicate;
  `outbox.md` drops the accepted limit.

# Evidence

- `frontend/lib/sync/domain/sync_status.dart`, `hasUndeliveredWork`
- `frontend/lib/sync/sync_module.dart`, `pendingUploads` and
  `pendingUploadCount()`
- `frontend/lib/sync/domain/sync_scheduler.dart`, the transfer pass and
  `uploadsStopped`
- `frontend/doc/architecture/outbox.md`, the accepted limit
- the review of `F091`
