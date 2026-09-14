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
none left to list, apart from blobs waiting to upload, which already wear
F085's upload badge. The sentence is dropped with this task (maintainer,
2026-09-14). §8 gains that the copy follows the notes both
ways.

The full copy is what a local backup or a restore (F045) starts from. It
is **not** a restore on its own: a device must never re-upload into an
account that came back empty.

## Decided in preparation (2026-09-14, with the maintainer)

```yaml
what_names_a_picture: >-
  a note row, trashed notes included, or a held version (a sibling's edit
  waiting for this editor to close). One answer for everything that asks:
  the download, the free, and what F085 already asks it for (the upload
  pass, the sign-out count, the launch drop), which can only keep or send
  more. A photo a sibling added while this device was typing into the note
  is on the device before the editor closes. Queued outbox payloads are not
  part of it: a picture only a fork branch names is pending (never freed)
  or moves to the copy without its bytes, and costs one download at worst
the_order_of_a_pass: >-
  first, free what no note names. Then, picking again before each blob:
  1. a pending upload a note names (the only copy is here)
  2. a wanted address a tile asked for, whose back-off has run out
  3. the backlog: named, not held, not deleted, not refused, not backing
     off, newest note first (non-web only)
notes_first: >-
  the backlog starts only once this session's pull has reached the end of
  the account's log. A new phone lists its notes, then starts on the
  pictures. Steps 1 and 2 are not gated: someone attached or is looking
lists_are_a_slice_stale: >-
  the names for choosing the backlog are read once per pass, and the
  backlog stage ends after a bounded slice of about a minute of
  downloading, so the next tick's pass reads them again. Names and the
  free are at most a slice stale. **The wanted set is what keeps visible
  pictures fresh**: a sibling's picture someone is looking at is fetched by
  its tile, or joins the wanted set and goes next (step 2), so the slice
  only delays pictures nobody is viewing
the_free_checks_again: >-
  the free does not trust the pass's read of names. It re-reads them inside
  the transaction that forgets the rows, as UnnamedBlobDrop does, and
  removes the bytes after it commits. A write between the start of the
  pass and the free (a conflict copy taking over a picture the pull just
  took off its note, say) must not lose its picture. A fresh check can only keep more, so it cannot loop
  against the download. Pending blobs are never candidates. The free runs
  on web too; only the widening of downloads is non-web
a_store_and_a_removal_never_interleave: >-
  rows go in the free's transaction and bytes after it, so a tile's open
  storing the same address in between would leave a row without bytes. It
  reads as held, is never downloaded again, and the picture never opens
  offline. A re-check alone does not close it, because a store writes the
  bytes and then the row. BlobStore is one instance for the whole app, so
  it serialises store and byte removal per address with an in-memory lock,
  and a removal under the lock removes bytes only when no row names the
  address. Every byte removal goes through it
kept_once_hashed: >-
  bytes that hash to their address are kept, whether or not a key on this
  device opens them and whether or not this build reads their framing, by
  `open` and by the pass alike. Such a picture is held, never downloaded
  again, and draws as today (the reserved space for no key, the glyph for
  framing), read from local bytes. This changes F085's "nothing is kept
  until it has both hashed and opened" and its boundary "nothing changes
  that open keeps fetched bytes only once they have opened", intended: the
  full copy F045 backs up from includes them. Bytes that do not hash to
  their address are the one refusal: not kept, and not asked for again by
  the pass in this process
failing_downloads: >-
  no response and a headers timeout are a route that is gone: the pass
  ends and nothing is backed off, as offline. A body timeout or a 5xx is
  about that blob: its address backs off (F085's schedule) and the pass
  ends, so the next pass starts on another blob. One policy for steps 2 and
  3. ApiClient marks which phase timed out and keeps the status null, so
  the record flush reads both as it does today. Uploads are unchanged
progress: >-
  the sync screen says how many pictures are not on this device yet while
  that is not zero, and says nothing on web. The icon stays quiet: a
  download reports no activity, as in F085. A count and not bytes, because
  an attachment entry carries no size. Keep itself shows nothing; the
  count answers "can I go offline now"
```

# Goal

Make every attachment the account holds available on the device without
the user having opened it, without slowing down the sync of notes.

# Acceptance Criteria

- After a first sync has finished and the transfer loop has caught up,
  every attachment the account's notes name opens with the device offline,
  including one only a held version names.
- On a first sync, no picture that nothing drew is downloaded before this
  session's pull has reached the end of the log. A note edited on another
  device during the download arrives on the next tick.
- An attachment added on another device is downloaded without anything on
  this device drawing it. A picture this device attaches while a backlog is
  downloading is uploaded before the next backlog download, and a picture a
  tile asks for is fetched before the next backlog download.
- After another device removes a picture and the edit has been applied
  here, its bytes leave this device once the loop has run, and nothing is
  sent to the server. Bytes waiting to upload are never freed, even if no
  note names them. A picture a note came to name after the pass started is
  not freed, and a picture a tile stores while the free removes it still
  opens offline afterwards.
- An address answered with `blob_deleted` is not downloaded again, and
  does not stop the other downloads.
- A picture whose bytes the account does not have yet is asked for again
  with F085's back-off, and does not hold up the other downloads. Neither
  does one that answers a 5xx or whose body times out.
- Bytes that hash to their address and no key here opens are kept and not
  downloaded again. Bytes that do not hash to their address are not kept
  and not asked for again by the loop in this process.
- The sync screen shows how many pictures are not on this device yet
  while that is above zero, and the number falls as they arrive. The web
  build shows no count, and keeps F085's wanted set: only what a tile
  asked for.
- `fvm flutter analyze` is clean and `fvm flutter test` passes.
  `frontend/doc/architecture/attachments.md` describes the full copy, the
  free and the order a pass runs in, and ADR-0014 says the copy is built.

# Evidence

- `frontend/lib/sync/domain/blob_service.dart` - `open`, downloads on
  demand and keeps only what opens; `fetchWanted` stops on any failure
- `frontend/lib/sync/domain/attachment_transfers.dart` - the pass, uploads
  then wanted
- `frontend/lib/sync/domain/unnamed_blob_drop.dart` - the check inside the
  transaction the free copies
- `frontend/lib/sync/domain/sync_engine.dart` - `_pullAll`, `drained`
- `frontend/lib/core/network/api_client.dart` - `_exchange` folds both
  timeouts into one `ApiException` with no status
- `frontend/lib/notes/data/held_note_versions_table.dart` - a held
  version's payload, the only place its pictures are named
- `frontend/doc/architecture/attachments.md` - "Fetching one back", and
  "Nothing evicts a blob"
- F084's "Decided in preparation" block - `applying_a_version` and
  `drawing_a_deleted_picture`
- F085's decisions - `the_wanted_set`, `unnamed_blobs`,
  `a_picture_no_key_opens`, and `AttachmentTransfers` in its plan
- `doc/adr/0014-attachments-as-content-addressed-blobs.md`
