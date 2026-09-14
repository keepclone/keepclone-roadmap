# Keep every attachment of the account on the device

# Abstract

Offline-first means the pictures too, not only what was scrolled to

# Context

Today a device downloads a blob only when something is about to draw it
(`BlobService.open`). A picture this device never displayed is not there
offline, which contradicts the premise of an offline-first app.

The 2026-09-13 design session
(`doc/design-notes/2026-09-13-attachments-simplified.md`) settled that
every device keeps a full copy of the account's attachments (ADR-0014):

- **Notes come first.** On a first sync the notes are fetched and
  applied before any attachment is downloaded. The prioritised fetch
  before the first pull already does that for records.
- **Recent work outranks the backlog.** Pulls and pushes keep their
  five-second rhythm. Downloads run in F085's attachment loop, after its
  deletes and uploads, starting with the most recently updated notes,
  and can be interrupted at any time.
- **The device holds what its notes name, and nothing else.** Downloading
  what is missing is one half. Freeing what no note names is the other.
- **The web client does not do this.** Browser storage is bounded and
  can be evicted, so web fetches on demand (U006 records the intention).

Arguments the session weighed and accepted:
- A phone holds the whole account's attachments. A per-device "only what
  I open" setting can come later.
- A first sync downloads everything over whatever network is up. "Only on
  Wi-Fi" is F087.

## Freeing bytes no note names

Added 2026-09-14, from the preparation of F084 and confirmed by the
maintainer there. F084 frees local bytes only on this device's own acts:
removing a picture, keep mine, and a note leaving the device. Applying a
version from the account frees nothing, and neither does releasing a
held version. So when another device removes a picture, its bytes stay
here once the edit arrives. That is accepted until this task.

```yaml
rule: >-
  bytes no note on this device names, and that are not waiting to upload,
  leave the device
not_a_delete: >-
  nothing is sent to the server. ADR-0014 §5 still has two acts that
  delete, and this is not a third: the device that removed the picture has
  already deleted it on the server
why_safe: >-
  a free never removes the only copy. Anything not waiting to upload is on
  the server, so a wrong free costs one download, never a picture. That
  covers a record this device cannot read, and the fork path. There, a
  pull applies the account's version a moment before the conflict copy
  takes over a picture only the queued edit named. That picture is waiting
  to upload, or it is moved to the copy without needing its bytes
deleted_answers: >-
  an address the account answered 410 blob_deleted for is not downloaded
  again. F084 keeps that set in memory in BlobStore, and this loop uses the
  same set
```

This settles part of ADR-0014. "What a device draws" says the sync screen
may list bytes no note names for inspection. With this task there are
none left to list, apart from blobs waiting to upload. The sentence
changes with this task. §8 gains that the copy follows the notes both
ways.

The full copy is what a local backup or a restore (F045) starts from. It
is **not** a restore on its own: a device must never re-upload into an
account that came back empty.

# Goal

Make every attachment the account holds available on the device without
the user having opened it, without slowing down the sync of notes.

# Acceptance Criteria

- After a first sync has finished and the transfer loop has caught up,
  every attachment the account's notes name opens with the device offline.
- On a first sync, notes are listed before any attachment download has
  finished, and a note edited on another device during the download
  arrives on the next tick.
- An attachment added on another device is downloaded without anything
  on this device drawing it.
- After another device removes a picture and the edit has been applied
  here, its bytes leave this device once the loop has run, and nothing is
  sent to the server. Bytes waiting to upload are never freed, even if no
  note names them.
- An address answered with `blob_deleted` is not downloaded again, and
  does not stop the other downloads.
- The web build keeps downloading on demand.
- `fvm flutter analyze` is clean and `fvm flutter test` passes.
  `frontend/doc/architecture/attachments.md` describes the full copy and
  the order it is fetched in.

# Open Questions

- How the sync screen says a first download is still running (a count,
  or bytes left), if at all.
- How a download that keeps failing for one blob keeps from blocking the
  rest. A deleted blob is settled above. What is still open is a
  `blob_not_found`, repeated 5xx responses, or bytes that will not open.
- When the free runs relative to the download pass, and whether the names
  it reads include held versions and trashed notes. It never costs more
  than a download again, but freeing a held version's picture while its
  editor is open would draw the reserved space until it comes back.

# Evidence

- `frontend/lib/sync/domain/blob_service.dart` - `open`, downloads on
  demand
- `frontend/lib/sync/domain/before_first_pull.dart` - the prioritised
  fetch
- `frontend/doc/architecture/attachments.md` - "Fetching one back", and
  "Nothing evicts a blob"
- F084's "Decided in preparation" block - `applying_a_version` and
  `drawing_a_deleted_picture`
- `doc/adr/0014-attachments-as-content-addressed-blobs.md`
