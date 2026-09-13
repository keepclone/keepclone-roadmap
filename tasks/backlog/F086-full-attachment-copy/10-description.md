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
- **A deleted picture's bytes leave the device** with the note or the
  removal that deleted them (F084), so the copy does not grow past what
  the account holds.
- **The web client does not do this.** Browser storage is bounded and
  can be evicted, so web fetches on demand (U006 records the intention).

Arguments the session weighed and accepted:
- A phone holds the whole account's attachments. A per-device "only what
  I open" setting can come later.
- A first sync downloads everything over whatever network is up. "Only on
  Wi-Fi" is F087.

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
- The web build keeps downloading on demand.
- `fvm flutter analyze` is clean and `fvm flutter test` passes.
  `frontend/doc/architecture/attachments.md` describes the full copy and
  the order it is fetched in.

# Open Questions

- How the sync screen says a first download is still running (a count,
  or bytes left), if at all.
- How a download that keeps failing for one blob (deleted, or refused)
  keeps from blocking the rest.

# Evidence

- `frontend/lib/sync/domain/blob_service.dart` - `open`, downloads on
  demand
- `frontend/lib/sync/domain/before_first_pull.dart` - the prioritised
  fetch
- `frontend/doc/architecture/attachments.md` - "Fetching one back", and
  "Nothing evicts a blob"
- `doc/adr/0014-attachments-as-content-addressed-blobs.md`
