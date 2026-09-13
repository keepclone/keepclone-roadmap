# Give every attachment one note, and a copy its own attachments

# Abstract

No dedupe, and a copied note seals its pictures again

# Context

The 2026-09-13 design session
(`doc/design-notes/2026-09-13-attachments-simplified.md`) settled that
**an attachment belongs to exactly one note** (ADR-0014). Two things in
today's client break that rule:

```yaml
dedupe: >-
  BlobService.attach hashes the plaintext and reuses an address this device
  already holds (BlobStore.addressForPlaintext, blobs.plaintextHash and its
  index, storeFetched writing the plaintext hash on the download path). The
  same picture on two notes becomes one blob.
shared_copies: >-
  NoteService makes a note out of another note's content in three places,
  and each takes the other note's `attachments` as they are: the conflict
  copy and the deleted-elsewhere restore (`forked.attachments`), and a
  version chosen in conflict review (`_chosen`, `copy.attachments`). Both
  notes then name the same blobs.
```

Neither mattered while the only thing that deleted a blob was a sweep that
checked every note. `F084` makes deleting explicit, and from then on a
shared blob means that deleting the copy (or letting it expire in the
trash) deletes the original's picture. That is why this task comes first.

Decided in the session:

- **Dedupe goes entirely.** The code, the column, the index and every
  sentence about it in the docs, with nothing left saying it once existed.
  ADR-0014 keeps it as a rejected alternative, and that is the only place
  it is named.
- **A copy seals its attachments again**: open the original's bytes
  (downloading them if needed), attach them as new blobs, and name those.
  This is `attach(open(hash))`, built from two calls that already exist.
  The server copying the bytes instead was rejected: the address is the
  hash of the bytes, so a server copy would need a re-wrapped header the
  server cannot write.
- A picture whose bytes can no longer be had (neither this device nor the
  account holds them) is left off the copy rather than named.

# Goal

Make "one attachment, one note" true in the client, so that deleting an
attachment can never reach a picture the user sees on another note.

# Acceptance Criteria

- Attaching the same bytes to two notes stores two blobs with two
  addresses. Nothing on the device keeps a hash of an attachment's
  plaintext.
- A conflict copy, a deleted-elsewhere restore and a version chosen in
  conflict review each name blobs no other note names, and each picture
  on them opens.
- A picture whose bytes neither this device nor the account holds is left
  off the copy, and the copy is still made.
- No document, comment or test describes deduplication, except ADR-0014's
  alternatives entry. The encryption spec no longer describes a
  device-local plaintext hash.
- `fvm flutter analyze` is clean and `fvm flutter test` passes.

# Open Questions

- **Where the byte copy runs.** A conflict copy is made inside fork
  resolution, which runs in the gate during a flush and inside a
  transaction. A download of up to 10 MiB does not belong inside that
  transaction. Preparation decides whether the copy seals its pictures
  before the transaction or as a step right after it, and what a failed
  download does to the resolution. Today a failed resolution leaves the
  branch held as a conflict and retries it on the next pass.

# Evidence

- `frontend/lib/sync/domain/blob_service.dart` - `attach`, the plaintext
  lookup
- `frontend/lib/sync/domain/blob_store.dart`,
  `frontend/lib/sync/data/blob_repository.dart`,
  `frontend/lib/sync/data/blobs_table.dart` - `addressForPlaintext`,
  `plaintextHash`, `blobs_by_plaintext_hash`
- `frontend/lib/notes/domain/note_service.dart` - the copy
  (`forked.attachments`) and `_chosen` (`copy.attachments`)
- `doc/encryption.md` - "The blob envelope", the plaintext-hash paragraph
- `frontend/doc/architecture/attachments.md` - "Dedup is local, and the
  index is not unique"
- `doc/adr/0014-attachments-as-content-addressed-blobs.md` - one note per
  attachment, and dedupe rejected
