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
  NoteService makes a note out of another note's content in four places,
  and each takes the other note's `attachments` as they are: the conflict
  copy made by the outbox gate (`keepBoth`), the copy made when a held
  version is released (`_release`), the deleted-elsewhere restore
  (`resolveDeleted`) - all three through `_writeConflictCopy` - and a
  version kept from conflict review (`keepMineOf`, `_chosen`). Both notes
  then name the same blobs.
```

Neither mattered while the only thing that deleted a blob was a sweep that
checked every note. `F084` makes deleting explicit, and from then on a
shared blob means that deleting the copy (or letting it expire in the
trash) deletes the original's picture. That is why this task comes first.

Decided in the design session:

- **Dedupe goes entirely.** The code, the column, the index and every
  sentence about it in the docs, with nothing left saying it once existed.
  ADR-0014 keeps it as a rejected alternative, and that is the only place
  it is named. Design notes are dated records of thinking and are not
  edited.
- **A copy gets pictures of its own.** The server copying the bytes was
  rejected: the address is the hash of the bytes, so a server copy would
  need a re-wrapped header the server cannot write.

Decided in preparation and its review (2026-09-13). Each point was weighed
against the design the session set out: a note never waits for its bytes
(ADR-0014 r14), no record flush waits on an attachment transfer (r15,
F085), deleting is explicit (r11, F084), and every device keeps a full
copy (r13, F086).

- **A picture is sealed again only when a surviving note still names
  it.** Otherwise the copy takes over the address as it is. Sealing every
  picture again would leave the original blob of a photo added in the
  offline edit named by no note. By then the flush has often uploaded
  it, and after F084 nothing finds it. It would also cost a second seal
  and a second upload.

  ```yaml
  fork:           the note keeps the account's version; a picture that
                  version names is sealed again, a picture only the local
                  edit named moves to the copy
  held_release:   the same, with the held version as the surviving note
  restore:        every picture is sealed again - the account's copies went
                  with the deleted note, and forgetting the note deletes
                  what its local row names (F084)
  keep_mine:      no sealing - the kept note takes the copy's addresses as
                  they are and the trashed copy's list is emptied; no bytes
                  and no session needed. A copy restored from the trash
                  comes back without pictures, which now live on the kept
                  note
  ```

- **Sealing happens before the transaction that writes the copy**, never
  inside it and never after it. Inside, sealing up to 10 MiB holds the
  database. After, the rejoin pass forgets the original in the same
  transaction that writes the copy, and once F084 lands forgetting deletes
  the bytes the step would need.
- **Sealing uses only bytes this device holds.** A picture this device
  cannot seal because it lacks the bytes, cannot open them or has no
  session is left off the copy, and the copy is still made. No copy ever
  downloads: a fork is resolved inside the record flush, and a download
  there is the transfer F085 takes out of it. Two alternatives were
  rejected. A copy that waits for its bytes hides the user's text and is
  the coupling r14 removed. A picture added to the copy later by the
  attachment loop needs a durable owed list and a second version, and has
  to be ordered against F084's deletes. The loss is small. It only
  reaches a picture the surviving note still has, so it is visible there.
  Before F086 that means a picture this device never drew. After F086 it
  means a picture the loop has not fetched yet.
- **A version arriving while a held release seals must not overwrite the
  local text.** At `endSession` the seal runs before the note stops
  counting as open. The general gap exists today, at launch and in
  `endSession`, and it is `B032`'s: a note already holding a version holds
  the next one too, and `_release` reads the held version inside its
  transaction. F083 depends on it and records no risk for the gap.
- **A picture that arrives with the other side of a conflict is never
  affected.** It is on the surviving note, and the copy is made from this
  device's own edit.

This **changes ADR-0014 §4**. Today §4 says a copy and a kept version seal
every picture again, "local first, else download", and that a picture is
left off only when neither the device nor the account holds it. The change
is intended, and this task rewrites that section.

# Goal

Make "one attachment, one note" true in the client, so that deleting an
attachment can never reach a picture the user sees on another note.

# Acceptance Criteria

- Attaching the same bytes twice, to two notes or to one note, stores two
  blobs with two addresses and gives two entries. Nothing on the device
  keeps a hash of an attachment's plaintext.
- After a fork, a held release, a restore or Keep mine, no address is named
  by two notes, and every picture on the copy or the kept note opens.
- A fork or held release gives the copy the address of a picture only the
  local edit named, and a new address for a picture the surviving note
  names. A restore gives every picture a new address. Keep mine leaves the
  kept note naming the copy's addresses and the trashed copy naming none.
- A picture a copy should seal again but whose bytes this device does not
  hold, or cannot open, is left off. The copy is still made, and nothing is
  requested from the server. Keep mine needs neither bytes nor a session.
- No blob is sealed while the transaction that writes the copy is open. A
  version arriving while `endSession` seals is held, not applied, and is
  the version the release writes.
- No document, comment or test in `frontend/` or `doc/` (design notes
  aside) describes deduplicating attachments or a note sharing a blob with
  another, except ADR-0014's alternatives. The encryption spec no longer
  describes a device-local plaintext hash. ADR-0014 §4 describes the rules
  above.
- `fvm flutter analyze` is clean and `fvm flutter test` passes.

# Evidence

- `frontend/lib/sync/domain/blob_service.dart` - `attach`, the plaintext
  lookup
- `frontend/lib/sync/domain/blob_store.dart`,
  `frontend/lib/sync/data/blob_repository.dart`,
  `frontend/lib/sync/data/blobs_table.dart` - `addressForPlaintext`,
  `plaintextHash`, `blobs_by_plaintext_hash`
- `frontend/lib/notes/domain/note_service.dart` - `_writeConflictCopy`
  (`forked.attachments`), `endSession` and `_release`, `resolveDeleted`,
  `keepMineOf` and `_chosen` (`copy.attachments`)
- `frontend/lib/sync/domain/sync_engine.dart` - `_resolveFork`, the
  transaction around the domain's resolution, and `_deliverPendingBlobs`
  running before the push; `frontend/lib/sync/domain/rejoin_reconciler.dart`
  - `run`, one transaction over the pass
- `doc/encryption.md` - "The blob envelope", the plaintext-hash paragraph
- `frontend/doc/architecture/attachments.md` - "Dedup is local, and the
  index is not unique"
- `doc/adr/0014-attachments-as-content-addressed-blobs.md` - one note per
  attachment (§4), and dedupe rejected
