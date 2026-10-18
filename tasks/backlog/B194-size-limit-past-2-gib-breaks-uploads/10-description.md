# Stop an attachment size limit of 2 GiB or more from breaking every upload

# Abstract

The operator can set the largest attachment the server accepts, and the
server starts with any value. At 2 GiB or more the server miscounts how
many bytes to read: from 2 to just under 4 GiB every picture upload is
answered 500, and from 4 GiB every picture is refused as not matching
its address. The pictures stay on the phone that took them and never
reach another device, and nothing tells the operator why.

# Context

Found in `T048`'s review, 2026-09-27 (its `40-log.md`, "Findings to
file"). Re-read on main at `488d77c4` for preparation:

```yaml
backend/src/main/kotlin/com/keepclone/backend/attachment/:
  AttachmentProperties.kt:20  maxBlobSize: DataSize, 10MB default;
                              bound from keepclone.attachment.max-blob-size
                              (Compose: KEEPCLONE_ATTACHMENT_MAX_BLOB_SIZE);
                              no check on its value
  AttachmentService.kt:55     maxBlobBytes = maxBlobSize.toBytes() (Long)
  AttachmentService.kt:214-216
    readCapped: body.readNBytes((maxBlobBytes + 1).toInt())
    -- the Long-to-Int narrowing wraps; this is where it breaks
  AttachmentService.kt:101    the digest check after the read
backend/.../server/ServerInfoController.kt:36
  the same number published as max_blob_bytes (Long) on /server/info;
  the core reads it as u64 (core/.../keepclone-sync/src/wire.rs:254)
```

What the wrap does, worked by hand (not run):

```yaml
cap 2 GiB up to 4 GiB - 2 bytes:
  cap + 1 narrows to a negative Int; readNBytes throws
  IllegalArgumentException, which no handler maps: a 500.
  The core reads a 5xx as "server unavailable": the picture stays
  owed, the pass sends no other upload, the last sync shows failed
cap 4 GiB - 1 byte:  narrows to 0; nothing read; the digest of no
  bytes misses the address: 400 hash_mismatch
cap 4 GiB and up:    narrows to a small count (1 at exactly 4 GiB);
  a blob longer than it is read short, its digest misses: 400
  hash_mismatch. The core keeps the picture owed and sends it again
  on every pass, each a failed attempt
```

The finding said a truncated blob is stored. It is not: the digest
check at line 101 refuses the short read, so the server never stores
bytes the device did not send (ADR-0001, ADR-0014 §2 hold). No picture
is lost; none gets through.

Below 2 GiB the read is sound, but Postgres is not. One `bytea` value
holds at most 1 GB, and a value read back in text form takes twice its
size, which fails past about 512 MiB. A cap between there and 2 GiB
starts, and a picture over that size fails at the database with a 500
that holds every later upload on that phone. ADR-0014 §3 keeps blobs
in `bytea` and leaves video out of scope, so pictures never need that
much.

Neighbours, each with its own fix:

```yaml
B195 (backlog, v2.1): Tomcat's max-swallow-size is fixed at 11MB; a cap
  raised past it turns the 413 into a dropped connection. Its fix makes
  the swallow size follow the cap. Shares AttachmentProperties.kt,
  application.yml and the README's "Bounding one blob"
B234 (done): a proxy's 413 is told apart from the server's by the
  blob_too_large body. Shares the README section; the 413 body is a
  contract it set
B236 (filed, no milestone): the same proxy 413 on a push, in the core.
  Shares no file
```

# Goal

No per-blob cap the operator can set makes uploads fail or come back
wrong. A cap the server cannot store and hand back is refused when the
server starts, with a message that names the setting and the highest
value it takes.

# Acceptance Criteria

- A cap above the highest value (4 GiB, the finding's case, among
  them) stops the server starting, and the failure names
  `keepclone.attachment.max-blob-size` and the highest value.
- A negative cap stops the server starting the same way.
- A cap exactly at the highest value starts the server, and
  `/server/info` publishes it in bytes.
- An upload under the default and under a lowered cap behaves as it
  does today: stored at the cap, the JSON 413 `blob_too_large` one
  byte over it, whether the length is declared or not.
- `backend/README.md`'s "Bounding one blob" states the highest value,
  why, and that the server does not start past it.

# Evidence

- `T048`'s `40-log.md`, review, "Findings to file", 2026-09-27
- `AttachmentService.kt:55, 96-101, 214-216`, `AttachmentProperties.kt:20`
  and `ServerInfoController.kt:36` at `488d77c4`
- `java.io.InputStream.readNBytes(int)`: a negative length throws
  `IllegalArgumentException`
- Postgres documentation: one field value is at most 1 GB; `bytea`'s
  hex output is two characters per byte
- `core/doc/architecture/attachments.md`, "What each answer to an
  upload does": a 5xx holds the uploads, a 400 keeps the picture owed
