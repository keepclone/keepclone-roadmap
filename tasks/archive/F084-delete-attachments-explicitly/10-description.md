# Delete an attachment when it is removed, and stop guessing what to delete

# Abstract

Removing a picture deletes it; the sweep and its guards go

# Context

Today deleting is inferred. Taking a picture off a note removes only the
reference (`NoteService.detach`). Once a day `BlobCollector` subtracts what
the notes name from what the account stores and proposes the difference to
`POST /attachment/blobs:collect`. Five guards protect that proposal against
five races. One of them skips the sweep while anything is waiting in the
outbox, which is always the case on an account that is full, so a full
account never gets its pictures' space back.

The 2026-09-13 design session
(`doc/design-notes/2026-09-13-attachments-simplified.md`) replaced that
with explicit deletion (ADR-0014):

```yaml
removing_a_picture: >-
  asks first, the way Keep does ("Delete this image?"), with no undo; then
  the blob is deleted on the server and on this device
a_note_leaving_a_device: >-
  delete forever, the trash window running out, or a tombstone pulled from
  another device - the device deletes the blobs the note names, locally and
  on the server. Every device that forgets the note may send the same
  deletes, and a repeat is harmless.
the_server: >-
  deletes the bytes and keeps a marker of no size in their place. An upload
  to a deleted address is refused, because only a device that has not heard
  of the delete could still hold those bytes. A download of one answers
  "deleted", which is different from "not found". A delete is never refused
  by the storage ceiling (ADR-0035).
the_sweep: >-
  removed, on both sides: BlobCollector, the reference-set hooks, the
  "Reclaim now" row and its key/value rows, GET /attachment/blobs,
  POST /attachment/blobs:collect, the grace window, the seq check and the
  trap written about it. T022 is deprecated with it.
```

Decided with the maintainer: the server may see a delete arrive next to a
note's purge, just as it already sees an upload arrive next to the push
that names it. What it stores still ties no blob to a note.

The review of `F083` (2026-09-13) found another way a blob loses its last
reference, and the maintainer settled the rule for it. Keep mine
(`NoteService.keepMineOf`) writes the copy's content over the original, so
a picture only the original had drops out of the original's list. Today
the sweep collects that blob; once this task removes the sweep, nothing
does. The copy's own pictures are not affected: they move to the kept note
in the same write.

**This is not a third act.** Removing a picture is itself a local write
that drops an entry, so ADR-0014 §5 keeps its two acts and widens the
first:

```yaml
acts_that_delete:
  - a local write drops an entry from a note's attachment list that the
    same write did not move to another note
  - a note leaves the device
```

Decided in preparation (2026-09-14), with the maintainer:

```yaml
applying_a_version: >-
  runs nothing in this task: no delete on the server, and no local free
  either. That includes releasing a held version, which is applying one.
  Freeing bytes no note names and that are not waiting to upload is the
  other half of F086's job (the device holds what its notes name). Until
  F086, the bytes of a picture deleted elsewhere stay on this device, which
  is acceptable while v2 is unshipped. It also keeps the fork path out: a
  free queued at apply would remove bytes the conflict copy names a moment
  later.
the_drop_rule: >-
  one helper in NoteService, called by this device's acts only: detach,
  keep mine and forget (forget covers a pulled tombstone, delete forever
  and the trash window). An entry is moved, not dropped, when another note
  names its address at the end of the same transaction.
offline: >-
  a table of its own, pending_blob_deletes, written in the transaction that
  drops the entry. That transaction also forgets the blob's local row, so a
  picture removed before it uploaded leaves the pending set, and the outbox
  hold (still here until F085) does not wait for an address no note names.
  The purge ledger is keyed by record and seq and does not fit.
flush_order: >-
  deletes go first in the flush, before the pull and the push. On a full
  account, pushing the edit adds a version, so room is freed before it.
server_marker: >-
  a row in attachment_blobs with an explicit deleted state, no bytes and
  size 0, not a table of its own and not a zero length someone has to know
  about: one lookup for an upload and a download, the primary key
  serialises a delete racing an upload, and the sums count it as 0 bytes
wire: >-
  DELETE /attachment/blobs/{hash} answers 204 every time, for a stored
  address, a marker or an address never stored (which gets a marker too),
  and never asks the ceiling. GET and PUT on a marker answer
  410 {"error": "blob_deleted"}. GET on an address never stored stays
  404 blob_not_found. One DELETE per address, the shape of
  DELETE /sync/records/{id}.
drawing_a_deleted_picture: >-
  collapse, with no hint. While the download is out the tile keeps the space
  the record reserves, as today. Once the account answers "deleted", the
  tile is not drawn and the card, the editor grid and the viewer lay out
  without it. A "syncing" hint would be a "removed" tile under another name.
  The 410 is remembered in memory, so a redraw does not ask again; a
  restart asks once more.
the_filter_decides_only_what_is_drawn: >-
  no write builds an attachment list from what the notes list or the editor
  watches. Detach, keep mine, the fork copy and every save read the table.
  Otherwise an edit could drop a filtered entry and send a delete nobody
  chose.
signing_out: >-
  the "not synced yet" warning counts queued deletes. Unlike a lost
  delete-forever request, which the trash window heals, a lost blob delete
  is never sent again, and its bytes count against a bounded account
  forever.
removed_with_the_sweep: >-
  AccountSequence and AccountRepository.lockAndReadLastSeq, which only
  :collect used, and attachment_blobs.created_at, which only the grace
  window read (dropped by a new migration; V2 is applied and is not
  edited). StorageCeiling, AccountStorage and AttachmentBlobStorage state
  their lock reasoning without pointing to AccountSequence.
```

`RejoinReconciler.run` was checked against the rejoin restore. It seals
every copy in `prepareDeleted` before its transaction, and the transaction
writes the copy and then forgets the original. Forgetting only queues the
deletes and a later flush sends them, so no seal can find its bytes gone.

A device that has not yet pulled the edit keeps showing a picture it
already holds. If it asks for bytes that are already deleted, it simply
does not draw that picture. Nothing says "removed" in day-to-day views.

# Goal

Make deleting an attachment an act the device performs, so storage comes
back the moment the user deletes, with no inference and nothing to guard.

# Acceptance Criteria

- Removing a picture asks for confirmation. Once confirmed, its blob is
  gone from the server and from this device, and the account's
  `total_bytes` shrinks by its size, including on an account that is full.
- A picture removed before it uploaded is never uploaded, and the note's
  edit is not held waiting for it.
- Keep mine deletes a picture only the original had, and none of the
  pictures it moved from the copy.
- Deleting a note forever, or the trash window expiring, deletes every
  blob the note names, on the server and locally. A device that pulls the
  note's tombstone deletes its local bytes and does not fail if the
  server's copy is already gone.
- Applying a version from the account, or releasing a held one, deletes
  nothing on the server and removes no local bytes.
- A delete this device could not send is sent by a later flush, and a
  flush sends deletes before it pulls or pushes.
- A deleted address refuses an upload, answers a download with
  `410 blob_deleted` rather than `blob_not_found`, and counts nothing
  towards the account's storage. Deleting is never refused by the storage
  ceiling, and deleting again answers the same.
- A device holding the bytes of a picture that another device has deleted
  shows it until the edit arrives. A device without the bytes keeps the
  reserved space while it asks; once told "deleted", the card, the editor
  and the viewer lay out without the picture, with no broken tile and no
  hint, and the device does not ask again. Saving that note keeps the
  entry the device was told is deleted, and sends no delete for it.
- Signing out warns about queued deletes the way it warns about unsent
  edits.
- Nothing in either component lists the account's blobs or proposes them
  for collection: no collector, no listing endpoint, no `:collect`, no
  grace window, no account-sequence check. Nothing in the docs describes
  them, except ADR-0014's alternatives, the dated design notes and the
  applied `V2__attachment_blobs.sql`.
- The backend suite, `fvm flutter analyze`, `fvm flutter test` and the
  wire tests in `test_live/` pass.

# Evidence

- `frontend/lib/sync/domain/blob_collector.dart`,
  `frontend/lib/sync/presentation/sync_screen.dart` (`_Reclaim`)
- `frontend/lib/notes/domain/note_service.dart` - `detach`,
  `deleteForever`, `_requestPurge`, `keepMineOf`, `forget`
- `frontend/lib/sync/domain/sync_engine.dart` - `_flush`, `_forget`,
  `_purgeFinishedRecords`; `frontend/lib/sync/domain/rejoin_reconciler.dart`
  - `run`
- `frontend/lib/notes/presentation/attachments/blob_image.dart` -
  `blobCanStillArrive`
- `backend/src/main/kotlin/com/keepclone/backend/attachment/` - the
  listing, `:collect` and the grace window;
  `backend/src/main/kotlin/com/keepclone/backend/account/AccountSequence.kt`
- `backend/doc/architecture/persistence.md` - "The collection rail is a
  lock, not a comparison"
- `doc/adr/0014-attachments-as-content-addressed-blobs.md`,
  `doc/adr/0035-an-accounts-storage-is-bounded.md` §4
