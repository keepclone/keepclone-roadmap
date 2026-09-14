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
  five-second rhythm. Downloads run in F085's transfer pass, after its
  uploads, starting with the most recently updated notes, and can be
  interrupted at any time. Deletes stay first in the record flush
  (F085's preparation).
- **The device holds what its notes name, and nothing else.** Downloading
  what is missing is one half. Freeing what no note names is the other.
- **The web client does not do this.** Browser storage is bounded and
  can be evicted, so web fetches on demand (U006 records the intention).

Arguments the session weighed and accepted:
- A phone holds the whole account's attachments. A per-device "only what
  I open" setting can come later.
- A first sync downloads everything over whatever network is up. "Only on
  Wi-Fi" is F087.

## Widening F085's wanted set

Added 2026-09-14, from the preparation of F085, where the maintainer
settled it. F085 gives the transfer pass a **wanted set**: addresses a
tile asked for and the account did not have yet. F085 builds it like this:

- it lives in memory in `BlobStore`
- each address backs off (5 s, doubling, capped at about 5 min), and
  launch and "Sync now" reset it
- when bytes arrive, the tile redraws
- a 410 takes an address out of the set and remembers it as deleted

This task **widens that set instead of replacing it**. On every build but
web, the set grows from "what a tile asked for" to every address a note
names that this device holds no bytes for, newest notes first. Web keeps
F085's set as it is: only what a tile asked for.

What the widening inherits, and has to hold up at full-copy scale:

```yaml
a_404: >-
  "not uploaded yet". It backs off per address, so a whole album whose
  uploading device is offline is asked about at most once every ~5 min
  per picture, not every pass
a_410: >-
  remembered as deleted and never asked again, via the same set F084
  added
no_key_opens_it: >-
  F085 keeps it out of the wanted set and draws the grey box, and today
  `open` keeps fetched bytes only once they have opened. For a full copy
  that means a picture no key opens is downloaded again on every pass
  unless this task changes one of the two (see Open Questions)
```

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
pending_blobs: >-
  never freed by this task. F085 found that the picker seals before it
  writes the entry, and a conflict copy seals before the transaction that
  names it, so "pending and named by no note" is briefly true of a
  picture that is about to be named. F085 drops those at launch, before
  anything can seal. What this task frees is only confirmed blobs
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
- A picture whose bytes the account does not have yet is asked for again
  with F085's back-off, and does not hold up the other downloads.
- The web build keeps F085's wanted set: only what a tile asked for.
- `fvm flutter analyze` is clean and `fvm flutter test` passes.
  `frontend/doc/architecture/attachments.md` describes the full copy and
  the order it is fetched in.

# Open Questions

- How the sync screen says a first download is still running (a count,
  or bytes left), if at all, and whether downloads pulse the sync icon the
  way F085's uploads do.
- How a download that keeps failing for one blob keeps from blocking the
  rest. F085 settles a 404 (back-off) and a 410 (remembered), so this is
  about the rest: bytes that do not match their address, framing that
  cannot be read, and repeated 5xx responses.
- A picture no key on this device opens. Either store bytes that match
  their address whether or not they open, since opening is a matter for
  drawing, or keep such an address out of the widened set until a keyring
  arrives. Otherwise it is downloaded on every pass.
- Whether the widened set is kept as a set at all, or read each pass as
  "named, not held, not deleted", with only the back-off in memory. An
  account's addresses can number in the thousands.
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
- F085's decisions - `the_wanted_set`, `unnamed_blobs`,
  `a_picture_no_key_opens`, and `AttachmentTransfers` in its plan
- `doc/adr/0014-attachments-as-content-addressed-blobs.md`
