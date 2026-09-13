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

**Applying a version from the account never deletes on the server.** Also
decided in that review, and it follows from ADR-0014: the device that
removes a picture is the one that deletes it.

```yaml
applying_a_version:
  server: >-
    never deletes anything. If the version dropped a picture, the device
    that dropped it has already deleted it. On the fork path the picture was
    never in the account's version: the pull applies that version over a
    note whose edit is still queued, and the conflict copy takes the picture
    over at the gate
  local_bytes: >-
    may be freed, but never those of a blob still waiting to upload,
    because those bytes are the only copy
```

`git revert --no-commit bcfdaa6` (F071's commit) is a fair start on the
client half. It conflicts with `51c22df` (F035) in ADR-0014 and the
attachment slice docs, and it does not reach the server's listing and
`:collect` endpoints, which came with F068.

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
- Deleting a note forever, or the trash window expiring, deletes every
  blob the note names, on the server and locally. A device that pulls the
  note's tombstone deletes its local bytes and does not fail if the
  server's copy is already gone.
- A deleted address refuses an upload, answers a download with a code
  that is not `blob_not_found`, and counts nothing towards the account's
  storage.
- A device holding the bytes of a picture that another device has deleted
  shows it until the edit arrives. A device without the bytes does not
  draw it, and draws no broken tile in its place.
- Nothing in either component lists the account's blobs or proposes them
  for collection: no collector, no listing endpoint, no `:collect`, no
  grace window. Nothing in the docs describes them, except ADR-0014's
  alternatives.
- The backend suite, `fvm flutter analyze`, `fvm flutter test` and the
  wire tests in `test_live/` pass.

# Open Questions

- The response codes for a deleted address, and whether the marker is a
  row in the blob table or a table of its own.
- Whether a delete this device cannot send yet (offline) is a queue of its
  own or shares the purge ledger.
- In the deleted-elsewhere restore, the copy has to be sealed before the
  original's blobs are deleted. Preparation checks that ordering against
  `RejoinReconciler`.
- Where the drop rule lives: in each write that drops an entry, or once,
  where a note's attachment list is replaced, and how that place knows the
  same write moved an entry to another note.

# Evidence

- `frontend/lib/sync/domain/blob_collector.dart`,
  `frontend/lib/sync/presentation/sync_screen.dart` (`_Reclaim`)
- `frontend/lib/notes/domain/note_service.dart` - `detach`,
  `deleteForever`, `_requestPurge`
- `frontend/lib/sync/domain/sync_engine.dart` - `_forget`,
  `_purgeFinishedRecords`
- `backend/src/main/kotlin/com/keepclone/backend/attachment/` - the
  listing, `:collect` and the grace window
- `backend/doc/architecture/persistence.md` - "The collection rail is a
  lock, not a comparison"
- `doc/adr/0014-attachments-as-content-addressed-blobs.md`,
  `doc/adr/0035-an-accounts-storage-is-bounded.md` §4
