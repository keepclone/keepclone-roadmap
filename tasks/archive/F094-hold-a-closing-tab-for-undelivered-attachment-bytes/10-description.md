# Hold a closing tab for a picture whose bytes have not reached the server

# Abstract

A picture attached online and cut off mid-upload closes with no question

# Context

`F091` holds a closing browser tab on `SyncStatus.hasUndeliveredWork`,
which is `pendingChanges > heldRows || activity == uploading`. Attachment
bytes have no outbox row (ADR-0014, `F085`: they travel on their own
loop), so the predicate cannot see them. Attaching dirties the note, so
the outbox row covers the picture until the row is flushed; the unasked
window opens after the row went and before the bytes did.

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

So the fact is kept by the one thing that already keeps the other half of
the predicate current: `SyncStatusTracker` reads it beside the outbox
count, and `SyncStatus` carries it as a **bool** ORed into
`hasUndeliveredWork`. A bool and not a count, because ADR-0032 §7 keeps
off the status anything that would republish it once per picture; and
too-large blobs stay off the axis, which is what that record's 2026-09-14
revision already decided for the picture's own mark. The shape, and the
permanent listener rejected against it, are argued in `30-plan.md`.

# Goal

A tab with a picture whose bytes have not reached the server asks before
it closes, the way one with a queued edit does.

# Acceptance Criteria

- `SyncStatus.hasUndeliveredWork` is true while some record names a
  pending blob the server has not refused as too large — including with
  an empty outbox and an idle activity, which is the cut upload — and
  false when the only pending blobs are too-large or named by no record.
- The fact comes from the tracker's own read, so it is true with no
  picture on screen and nothing listening to `SyncModule.pendingUploads`.
- The status carries a bool, not a count: two pending pictures and three
  publish the same status value, so delivering one of several
  republishes nothing.
- Health, loudness, severity, the remedy, the badge, `isSettled` and
  every sentence the sync screen shows say exactly what they said before.
- ADR-0032 carries a dated revision saying bytes joined the exit
  predicate, with no claim edited; `outbox.md` drops the accepted limit,
  and `sync-status.md`'s closing-tab bullet says what the question now
  covers and that the icon beside it can read settled.

# Evidence

- `frontend/lib/sync/domain/sync_status.dart`, `hasUndeliveredWork`
- `frontend/lib/sync/domain/sync_status_tracker.dart`, `_read` and
  `_Facts`
- `frontend/lib/sync/sync_module.dart`, `pendingUploads` and
  `pendingUploadCount()`
- `frontend/lib/sync/domain/attachment_transfers.dart`, `_nextUpload` —
  what the pass would actually send, which is what the tab should ask
  about
- `frontend/doc/architecture/outbox.md`, the accepted limit
- `doc/adr/0032-what-the-app-says-about-sync.md`, §7 and its 2026-09-14
  revision
- the review of `F091`
