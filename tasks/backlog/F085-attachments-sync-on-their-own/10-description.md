# Sync a note at once, and its attachments on their own

# Abstract

A note stops waiting for its bytes; transfers leave the record flush

# Context

Today a note naming a blob the server has not confirmed is held by the
outbox gate under `blobs-not-yet-stored`, and the upload runs inside the
record flush, between the pull and the push. Because of that coupling,
every problem with an attachment becomes a note that does not sync:
- a device that is offline for uploads
- an attachment that is too large
- an account that is full

And a 10 MiB upload delays every edit queued behind it.

The 2026-09-13 design session
(`doc/design-notes/2026-09-13-attachments-simplified.md`) separated the two
(ADR-0014, ADR-0028):

```text
record flush (every 5 s)        attachment transfers (their own loop)
  pull newest changes             deletes queued      (free space first)
  push own edits                  uploads pending     (the only copy is here)
  purge                           downloads           (F086)
```

- **A note is pushed as soon as it is written.** Its attachments follow
  whenever their transfer finishes. A sibling that has the note before the
  bytes draws the space the record's dimensions reserve (ADR-0034), and
  the picture appears once the bytes arrive.
- **`blobs-not-yet-stored` goes**: the hold reason, the gate's check, the
  `RecordHandler.blobsIn` hook, the engine's `pendingBlobUploads` callback,
  and the sentences and tests about them. ADR-0028 already lists five
  reasons.
- **Only a blob some note still names is uploaded.** A picture sealed and
  never put on a note, or taken off before it went up, is dropped
  locally. Nothing on the server would ever find it again.
- **Each attachment says where it is**, on the device that attached it:
  uploading, or on the server. How that looks is decided from a rendered
  picture, not a description.

# Goal

Make a note sync as a note and an attachment sync as an attachment, so
that no attachment can stop a note from reaching the user's other devices.

# Acceptance Criteria

- A note with an attachment the server has not got reaches a second
  device on its next pull, and the picture appears on that device once the
  bytes are uploaded, without the note being edited again.
- No record flush waits on an attachment transfer: an edit made while a
  large upload is running is pushed on the next tick.
- The outbox gate has no hold reason about attachments. `OutboxHold` has
  five values, and `RecordHandler` has no hook asking which blobs a payload
  names.
- A blob no note names is never uploaded.
- On the device that attached a picture, the picture shows whether it is
  uploading or on the server.
- `fvm flutter analyze` is clean, and `fvm flutter test` and the wire tests
  in `test_live/` pass. `frontend/doc/architecture/outbox-gate.md`,
  `attachments.md` and `sync-engine.md` describe the separated loops.

# Carried over from F084

- **A 410 on upload stops being unreachable.** Today `BlobService`
  treats `blob_deleted` on an upload as severe and keeps the blob pending:
  a removal takes its pending row in the same commit, so nothing reaches
  it. Once a note is pushed before its bytes, another device can delete
  the picture while this device's upload is still out. Then this device
  stops owing the upload, remembers the delete, and keeps the bytes; F086
  frees them (maintainer, 2026-09-14).
- **The broken-tile text for a 404.** The glyph's label and the viewer's
  sentence still say "This image is no longer on the account.", written
  for a blob the sweep collected. Since F084 a 404 means the account never
  stored the address, and a deleted one draws no tile at all.

# Open Questions

- What drives the transfer loop: a step started after each flush, or a
  timer of its own. Also how it stops when the app leaves the foreground
  and what it reports to the sync status.
- The upload status indicator on a tile, to be shown to the maintainer
  rendered.

# Evidence

- `frontend/lib/sync/domain/sync_engine.dart` - `_flush`
  (`_deliverPendingBlobs` between pull and push), `_awaitsBlobs`
- `frontend/lib/sync/domain/outbox_hold.dart` - `blobsNotYetStored`
- `frontend/lib/sync/domain/record_handler.dart` - `blobsIn`
- `frontend/lib/sync/domain/blob_service.dart` - `uploadPending`
- `frontend/doc/architecture/attachment-grid.md` - the four states of a
  tile
- `doc/adr/0028-outbox-gate.md`, `doc/adr/0014-attachments-as-content-addressed-blobs.md`
