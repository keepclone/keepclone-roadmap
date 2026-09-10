# Seal, cache and upload what a note attaches

# Abstract

A blob has to be sealed, kept and delivered before a note can hold one

# Context

`F068` gives the server somewhere to put a blob and four calls over it. This
is the client side: turning bytes into an encrypted blob, keeping it on the
device, getting it to the server, and fetching one back on demand. Nothing
here knows what a note is.

Split out of `F015` on 2026-09-10. Settled there, for this part:

```yaml
crypto: >-
  A fresh content key per blob, wrapped by the account's epoch key, as
  `SyncCodec` does for a record envelope (`doc/encryption.md`). The
  *ciphertext* is what gets hashed, so two accounts holding the same image
  produce different addresses - isolation that is structural rather than
  something the crypto is trusted for (ADR-0014 r3).

pinning: >-
  A blob this device attached is kept and retried until the server confirms
  it stored - until then this device holds the only copy. It is uploaded
  again when the server reports it does not have it, which is what makes the
  residual race in `F071` cost a round trip instead of an image.

cache: >-
  Blob bytes are fetched lazily - only what something is about to draw. A
  device holds the complete reference set (every note record carries its own
  list) while caching almost no bytes, which is what lets `F071` work
  without downloading the account.
```

## What this task's own preparation settled

```yaml
slice: >-
  `sync/`, not a slice of its own and not `core/`. Zero new edges in the
  registry: sync already holds the per-session stack the upload needs (the
  `ApiClient` and the keyring), the scheduler that drives it, and the gate
  that will hold a note. The asymmetry with the backend's `attachment/`
  slice is honest - there a blob is a table with its own key and its own URL
  space, here it is the same session, the same keyring and the same
  scheduler as a record.

envelope: >-
  A blob is **self-contained**: a fixed binary header in front of the
  ciphertext, and the address is SHA-256 over the whole uploaded byte
  string. JSON and base64url would cost a third of 10 MiB twice over. No
  AAD - content-addressing plus the note's own seal is what binds a blob to
  a note, which ADR-0034 already says in as many words. The framing is a
  cross-client contract and belongs in `doc/encryption.md` beside the record
  envelope, not in a task.

dedup: >-
  A **device-local plaintext-hash index**, never on the wire. Attaching
  bytes looks there first and returns the address the account already has,
  so the same bytes attached twice are one local blob and one upload while
  content keys stay fresh and random. Account-scoped convergent encryption
  was rejected - ADR-0014 rejects convergent encryption by name, and
  reviving a narrowed form needs its own decision. Doing nothing was
  rejected because it cannot be undone: two blobs of identical bytes have
  different random keys, so no migration can ever merge them.

eviction: >-
  **None, deliberately.** Every fetched blob stays. The reference set is
  capped by what the account holds, so the cache cannot exceed it, and a
  budget can be added later without changing anything here. What that makes
  trivially true today is that a blob this device attached is never evicted;
  the retention rule becomes load-bearing the day eviction exists.

platform: >-
  Bytes go in files under the directory `path_provider` names, beside
  `keepclone.sqlite`, **behind a port**. The port is not speculation about
  web: it is what lets a unit test hold blob bytes without a filesystem, and
  it is where an IndexedDB implementation would go if the database ever
  grows one - `AppDatabase` opens through `dart:io` and `NativeDatabase`
  today, so web is already out of reach for reasons that are not this
  task's.

upload: >-
  Inside the flush, after the pull and before the push. A note's bytes are
  stored in the same pass that would carry the note, rather than a tick
  later, and the scheduler's in-flight guard already stops two passes
  overlapping.
```

## What moved out of this task

**The outbox hold is not built here.** `blobs-not-yet-stored` (ADR-0028's
sixth reason) is a fact about a note referencing a hash, and a note has
nowhere to name one until the `attachments` field exists. The gate asks the
domain that owns the record rather than reading a note's field itself
(ADR-0023), so the hold belongs with the field and not with the pipeline.

`F070` is being split at that seam: the field, the record handler's hook and
the hold in one task, the drawing in another. ADR-0028's 2026-09-10 revision
says the behaviour lands with `F069` and will need that one line corrected.

# Goal

Make an attachment a thing the client can hold: sealed with the account's
keys, stored on the device, delivered to the server, and fetched back on
demand - so that the task naming one from a note has something to name.

# Acceptance Criteria

- Attaching bytes seals them, stores them locally and yields a content
  address, with the device offline throughout.
- The same bytes attached twice resolve to one local blob and one upload,
  across a restart, without the plaintext hash reaching the wire.
- A blob attached on this device is uploaded on the next flush and retried
  until the server confirms it stored. A blob put back into the pending set
  is uploaded again rather than treated as lost - which is how `F071` acts
  on a blob the account turns out no longer to hold.
- Fetching a blob the device does not hold downloads it, refuses bytes that
  do not hash to the address they came from, and opens it. A blob whose key
  does not open it fails as `DecryptionFailure` and is not written to the
  cache as valid.
- Bytes larger than what the server will store are refused at the point of
  attaching, before anything is sealed or written.
- The blob store reaches its bytes through a port, so a unit test holds them
  without touching a filesystem; nothing here reaches the network in a unit
  test.
- `doc/encryption.md` specifies the blob envelope byte for byte, as a
  cross-client contract.
- `frontend/doc/architecture.md` and the `sync` slice record describe where
  blob bytes live, which slice owns them, and that nothing evicts one.

# Evidence

- `doc/encryption.md:184-222` - the record envelope this mirrors, and where
  the blob envelope goes
- `doc/adr/0014-attachments-as-content-addressed-blobs.md` - hashing the
  ciphertext, lazy fetching, and the pin that heals the residual race
- `doc/architecture/wire-contract.md:122-155` - the four calls, built; and
  the sentence saying the client half is not
- `backend/.../attachment/dto/AttachmentDtos.kt` - the address is a
  lowercase SHA-256 in hex, and the refusal codes a client acts on
- `frontend/lib/core/crypto/crypto_suite.dart` - `seal`/`open`
- `frontend/lib/sync/domain/sync_codec.dart` - the reference envelope
- `F015` - the preparation session this was split out of
