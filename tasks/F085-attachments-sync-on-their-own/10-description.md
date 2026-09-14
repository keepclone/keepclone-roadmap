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
(ADR-0014, ADR-0028). Preparation (2026-09-14) moved the deletes back into
the record flush, see below:

```text
record flush (every 5 s)        attachment transfers (the same tick)
  deletes queued (room first)     uploads pending   (the only copy is here)
  pull newest changes             downloads         (the wanted set; F086
  push own edits                                     widens it)
  purge
```

- **A note is pushed as soon as it is written.** Its attachments follow
  whenever their transfer finishes. A sibling that has the note before the
  bytes draws the space the record's dimensions reserve (ADR-0034), and
  the picture appears once the bytes arrive.
- **`blobs-not-yet-stored` goes**: the hold reason, the gate's check, the
  engine's `pendingBlobUploads` callback, and the sentences and tests about
  them. ADR-0028 already lists five reasons. The `RecordHandler.blobsIn`
  hook stays, for the launch drop (see `unnamed_blobs`).
- **Only a blob some note still names is uploaded.** A picture sealed and
  never put on a note is dropped locally, and one taken off before it went
  up is already dropped by F084. Nothing on the server would ever find it
  again.
- **Each attachment says where it is**, on the device that attached it:
  uploading, or on the server.

## Decided in preparation (2026-09-14, with the maintainer)

```yaml
what_drives_the_transfers: >-
  the scheduler's existing tick starts the record flush and, when none is
  running, a transfer pass. Each has its own in-flight guard, so a tick
  during a long upload still runs the flush. "Sync now" starts both. No
  second timer: it would duplicate the activation handling
leaving_the_foreground: >-
  the exit path neither starts nor waits for a transfer; its two-second
  bound is for the edit. An upload the OS cuts off stays pending and starts
  over at the next launch
signing_out: >-
  the release cancels the transfer pass instead of waiting for it, and
  still waits for the record flush as today. An interrupted upload stays
  pending. The sign-out warning counts pending uploads a note names, the
  way F084 counts queued deletes: a note is no longer held for its bytes,
  so signing out with one leaves every other device a grey box for good
deletes_stay_first_in_the_record_flush: >-
  as F084 built. ADR-0014 contradicts itself: §5 sends deletes before
  anything else, §7's table puts them on the transfer loop, and two loops
  side by side cannot keep that order. A delete has no body and its order
  against the push matters on a full account; an upload is large and its
  order does not. ADR-0014 §7's table changes, intended: flush = deletes,
  pull, push, purge; transfers = uploads, downloads
a_404_is_not_yet: >-
  since the note arrives before its bytes, a 404 means "not uploaded yet".
  The tile draws the reserved grey box, never the broken glyph, and the
  address joins the wanted set
the_wanted_set: >-
  the addresses a draw asked for and the account did not have yet. Each
  transfer pass asks again for those whose time has come, backing off per
  address: 5 s, doubling, capped at about 5 min. Launch (it lives in memory)
  and "Sync now" reset it. There is nothing to wait for but time: an upload
  carries no seq. When bytes arrive they are stored and the tile redraws
  without being rebuilt. F086 widens the set to every picture a note names
  (web stays on demand), so F086 extends this rather than replacing it
the_broken_glyph: >-
  only for bytes that do not match their address or whose framing cannot
  be read. Its label and the viewer's sentence stop saying "no longer on
  the account"
a_picture_no_key_opens: >-
  DecryptionFailure keeps the grey box and stays out of the wanted set: the
  account has the bytes, so there is nothing to ask for again, and a keyring
  arriving is what opens it
unnamed_blobs: >-
  the upload pass skips a pending blob no note names and leaves it pending:
  the picker seals before it writes the entry, and a conflict copy seals
  before the transaction that names it, so dropping on sight would race
  both. At launch, before anything can seal (before the first flush and
  before the post-frame releaseHeldVersions, which seals copies), pending
  blobs nothing names leave the device: only a process that died between
  the seal and the entry leaves one. Asking which addresses a note names
  goes through the record gateway
unnamed_blobs_corrected_in_execution: >-
  (maintainer, 2026-09-14) "named" for the launch drop is named by a note
  row or by a queued outbox row's payload. On the fork path the pull
  applies the account's version over the note before the gate finds the
  fork, so a picture only the queued edit named is pending and named by no
  note row; if resolving the fork fails, the branch stays held as
  `conflict` across restarts, and a drop in that gap would delete the only
  copy the conflict copy later names. The payload half keeps the handler
  hook `blobsIn`. The drop checks names and deletes the rows in one
  transaction and removes the bytes after it. It runs in `App.initState`,
  its pending set read before `SyncModule` is built (no `BlobService`, so
  nothing can seal); `main.dart` cannot reach the gateway before `runApp`.
  The upload pass may keep skipping such a picture: the copy names it later
the_sync_icon: >-
  the existing "uploading" pulse while an upload runs, from either pass.
  No count on the badge, and a transfer failure never changes health:
  offline already shows as offline, too large shows on the tile and a full
  account is F077's
the_tile_mark: >-
  option A of the rendered sheet: a small cloud-upload badge on a dark
  translucent circle in the tile's bottom-right corner while the picture is
  not on the server, and nothing once it is. On the card, the editor grid
  and the viewer. Hidden on a tile too small to hold it. It tracks "not on
  the server yet" only; an upload goes in one piece, so there is no
  progress to show. F077 puts its "waiting, account full" and "too large"
  marks in the same corner
```

# Goal

Make a note sync as a note and an attachment sync as an attachment, so
that no attachment can stop a note from reaching the user's other devices.

# Acceptance Criteria

- A note with an attachment the server has not got reaches a second
  device on its next pull. There it draws the reserved space, not a broken
  glyph, and the picture appears once the bytes are uploaded, without the
  note being edited and without the screen being left.
- No record flush waits on an upload: an edit made while a large upload is
  running is pushed on the next tick. Queued blob deletes are still sent
  first in the record flush, before the pull and the push.
- The outbox gate has no hold reason about attachments. `OutboxHold` has
  five values, the gate asks no payload which blobs it names, and
  `SyncEngine` has no upload callback.
- A blob no note names is never uploaded. One left pending by a process
  that died before naming it is gone from the device after the next launch,
  and nothing sealed in that launch is touched. A picture only a queued
  outbox row names (a fork branch held as `conflict`) survives a launch.
- An address the account did not have is asked for again no sooner than
  its back-off allows (5 s, doubling, capped at about 5 min), and at once
  after "Sync now". Bytes that do not match their address draw the broken
  glyph, whose words no longer say the image is gone from the account.
- An upload answered `410 blob_deleted` leaves the pending set, the address
  is remembered as deleted, and the bytes stay on the device.
- On the device that attached a picture, its tile on the card, in the
  editor grid and in the viewer carries the corner badge while the picture
  is not on the server, and loses it once the server confirms, without the
  screen being left. The badge has an accessible name and never changes a
  tile's size.
- While an upload runs, the sync icon shows the uploading pulse; the badge
  counts edits only, and a failed upload leaves health as it was.
- Signing out does not wait for an upload in flight, the interrupted blob
  stays pending, and the sign-out dialog warns when a pending upload is the
  only unsent work.
- `fvm flutter analyze` is clean, and `fvm flutter test` and the wire tests
  in `test_live/` pass. `frontend/doc/architecture/outbox-gate.md`,
  `attachments.md`, `attachment-grid.md`, `sync-engine.md` and
  `sync-scheduler.md` describe the separated loops, and ADR-0014 §7's table
  says where deletes run.

# Carried over from F084

- **A 410 on upload stops being unreachable.** Today `BlobService`
  treats `blob_deleted` on an upload as severe and keeps the blob pending:
  a removal takes its pending row in the same commit, so nothing reaches
  it. Once a note is pushed before its bytes, another device can delete
  the picture while this device's upload is still out. Then this device
  stops owing the upload, remembers the delete, and keeps the bytes; F086
  frees them (maintainer, 2026-09-14).
- **The broken-tile text for a 404.** Settled above: a 404 no longer draws
  the glyph at all.

# Evidence

- `frontend/lib/sync/domain/sync_engine.dart` - `_flush`
  (`_deliverPendingBlobs` between pull and push), `_awaitsBlobs`
- `frontend/lib/sync/domain/outbox_hold.dart` - `blobsNotYetStored`
- `frontend/lib/sync/domain/record_handler.dart` - `blobsIn`
- `frontend/lib/sync/domain/blob_service.dart` - `uploadPending`, `open`
- `frontend/lib/sync/domain/sync_scheduler.dart` - `_tick`, `_release`
- `frontend/lib/notes/presentation/attachments/blob_image.dart` -
  `blobCanStillArrive`: a 404 draws the broken glyph today, and Flutter's
  `ImageCache` never retries a failed load while the tile stays mounted
- `frontend/lib/notes/domain/editor_session.dart` - `_attachImage`, which
  seals before the entry is written
- `frontend/doc/architecture/attachment-grid.md` - the states of a tile
- `doc/adr/0028-outbox-gate.md`,
  `doc/adr/0014-attachments-as-content-addressed-blobs.md` (§5 against §7)
- The rendered sheet of options A-D (2026-09-14, this preparation)
