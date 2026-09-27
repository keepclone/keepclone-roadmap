# Keep a per-blob cap of 2 GiB or more from breaking or truncating every upload

# Abstract

The upload read sizes its buffer as `(maxBlobBytes + 1).toInt()`. At a
per-blob cap of 2 GiB or more the `Long` wraps: a negative count makes
every upload fail, and a count that wraps to a small positive number
stores every picture truncated to it. `T048` makes the cap an
operator's setting (`KEEPCLONE_ATTACHMENT_MAX_BLOB_SIZE`, README
"Bounding one blob"), so such a value is one environment variable
away, and nothing refuses it at start.

# Context

Found in `T048`'s review, 2026-09-27 (its `40-log.md`, "Findings to
file"). Read on `feat/T048-retry-a-refused-attachment` at `a4869d0a`
(the same lines at `5bd312a6`):

```yaml
backend/src/main/kotlin/com/keepclone/backend/attachment/:
  AttachmentProperties.kt:20  maxBlobSize: DataSize (10 MB default)
  AttachmentService.kt:55     maxBlobBytes = maxBlobSize.toBytes() (Long)
  AttachmentService.kt:96-100 a declared length over the cap refused,
                              then readCapped(body)
  AttachmentService.kt:214-216
    readCapped: body.readNBytes((maxBlobBytes + 1).toInt());
                bytes.size > maxBlobBytes -> BlobTooLargeException
backend/README.md (T048's branch) "Bounding one blob": the setting
```

What the wrap does, worked by hand:

```yaml
cap 2 GiB (2^31):   2^31 + 1 -> toInt -2147483647: readNBytes throws
                    IllegalArgumentException; every upload a 500
cap 3 GiB:          -1073741823: the same
cap 4 GiB (2^32):   2^32 + 1 -> toInt 1: one byte read, 1 <= cap, the
                    picture stored as its first byte, answered as
                    stored; every device then fetches a broken picture
```

The truncation is the worse half: nothing fails, and the ciphertext the
server stores is not the one the device sent (ADR-0001: the server
hands a blob back verbatim).

Below 2 GiB the read already buffers the whole blob on the heap, so the
practical ceiling is lower than the `Int` one; that is a sizing
question for the operator, not this bug.

## Open questions

- The shape: refuse at start a cap the read cannot hold (a bound on
  `AttachmentProperties`, the server not starting with a message that
  names the setting), or a read whose count is not an `Int`.
- The highest cap to accept, if a bound: `Int.MAX_VALUE - 1`, or a
  lower figure the README states with a reason (heap, the storage
  column's own limit).

# Goal

No per-blob cap an operator can set makes the server fail or truncate
uploads: a cap it cannot honour is refused where it is set, and says
why.

# Acceptance Criteria

- A test at the chosen boundary: a cap of 4 GiB either refuses to
  start (the message names `keepclone.attachment.max-blob-size`) or
  stores an upload whole. Red on `T048`'s tip for the truncation.
- A cap just under the boundary still refuses a body one byte over it
  with the JSON 413.
- `backend/README.md`'s "Bounding one blob" states the highest cap the
  server takes.
- `cd backend && ./gradlew test` passes.

# Evidence

- `T048`'s `40-log.md`, review, "Findings to file", 2026-09-27
- `backend/src/main/kotlin/com/keepclone/backend/attachment/AttachmentService.kt:55, 96-100, 214-216`
  and `AttachmentProperties.kt:20` on `feat/T048-retry-a-refused-attachment`
- `java.io.InputStream.readNBytes(int)`: a negative length throws
  `IllegalArgumentException`
- Depends on `T048`: it makes the cap an operator's setting and adds
  the README section this states the ceiling in
