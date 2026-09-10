# Seal, cache and upload what a note attaches

# Abstract

A blob has to be sealed, kept and delivered before a note can hold one

# Context

`F068` gives the server somewhere to put a blob. This is the client side of
that: turning bytes into an encrypted blob, keeping it on the device,
getting it to the server, and fetching one back when a note needs it. No
UI - `F070` draws what this stores, and `F072` and its siblings are what
produce bytes in the first place.

Split out of `F015` on 2026-09-10. Settled there, for this part:

```yaml
crypto: >-
  A fresh content key per blob, wrapped by the account's epoch key, exactly
  as `SyncCodec` does for a record envelope (`doc/encryption.md`). The
  *ciphertext* is what gets hashed, so two accounts holding the same image
  produce different addresses - that isolation is structural rather than
  something the crypto is trusted for (ADR-0014 r3).

ordering: >-
  The note's outbox row is HELD until its blobs are stored server-side,
  under a new typed hold reason (ADR-0028). No sibling device ever pulls a
  note referencing a hash that 404s. This is why attaching stays possible
  offline, which uploading synchronously would not be, and `F046`'s
  held-records screen is already the surface that reports it.

pinning: >-
  A blob this device attached is pinned locally until the server confirms
  it stored - until then this device holds the only copy. It also
  re-uploads a pinned blob the server no longer has, which is what makes
  the residual race in `F071` cost a round trip instead of an image.

cache: >-
  Blob bytes are fetched lazily - only what something is about to draw. A
  device holds the complete reference set (every note record carries its
  own list) while caching almost no bytes, which is what lets `F071` work
  without downloading the account.
```

Bytes do not go in SQLite. Files under a directory `path_provider` names,
with a drift table for the metadata, keeps a large blob out of the database
and off the query path.

# Goal

Make an attachment a thing the client can hold: sealed with the account's
keys, stored on the device, delivered to the server in an order that never
publishes a dangling reference, and fetched back on demand.

# Acceptance Criteria

- Attaching bytes seals them, stores them locally, and yields a content
  address, with the device offline throughout.
- The same bytes attached twice resolve to one local blob and one upload.
- A note referencing a blob that is not yet stored server-side is held in
  the outbox with a typed reason, and is released once the blob is stored.
- A blob this device attached is not evicted before the server confirms it,
  and is re-uploaded if the server reports it does not have it.
- Fetching a blob the device does not hold downloads and opens it; a blob
  whose key does not open it fails as `DecryptionFailure` and is not
  written to the cache as valid.
- Nothing here reaches the network in a unit test.
- `frontend/doc/architecture.md` and the `sync` and `notes` slice records
  describe where blob bytes live and which slice owns them.

# Open Questions

- **Eviction for blobs this device did not attach.** Pinning covers the
  device's own; what governs the rest - a size budget, an age, or nothing
  at first - is unsettled.
- **Where the bytes sit per platform.** This client ships to Android, web
  and Linux desktop from one tree, and a web build has no filesystem in the
  sense the other two do.
- **Which slice owns the blob store.** It is storage plumbing that `notes`
  consumes and `sync` delivers; `core/` is a third candidate.

# Evidence

- `doc/encryption.md:184-222` - the record envelope this mirrors
- `doc/adr/0028-outbox-gate.md` - the hold mechanism, and what a typed
  reason obliges
- `doc/adr/0014-attachments-as-content-addressed-blobs.md` - hashing the
  ciphertext, and why
- `frontend/lib/core/crypto/crypto_suite.dart` - `seal`/`open`, and the
  suite name written into an envelope
- `frontend/lib/sync/domain/sync_codec.dart` - the reference implementation
  of an envelope
- `F015` - the preparation session this was split out of
