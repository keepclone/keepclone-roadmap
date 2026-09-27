# Refuse an oversize upload with the JSON 413 whatever the per-blob cap is

# Abstract

Tomcat reads and discards at most `max-swallow-size` of a body the
application answered without reading, and aborts the connection past
it. The setting is fixed at 11MB, sized to clear the 10 MB default
cap. `T048` makes the cap an operator's setting: raise it past 11MB
and an upload over the cap, refused before its body is read, reaches
the device as a reset rather than as the JSON 413. The device reads a
reset as a network failure and retries the upload forever. The
README's "Bounding one blob", where the operator moves the cap, does
not mention it.

# Context

Found in `T048`'s review, 2026-09-27 (its `40-log.md`, "Findings to
file"). Read on `feat/T048-retry-a-refused-attachment` at `a4869d0a`:

```yaml
backend/src/main/resources/application.yml:22-31:
  "An oversized attachment is refused before its body is read, so this
   has to clear keepclone.attachment.max-blob-size with room for the
   framing. Not unlimited: swallowing whatever a client cares to send
   is the cost this bound exists to cap."
  max-swallow-size: 11MB
application.yml:111  keepclone.attachment.max-blob-size: 10MB
AttachmentService.kt:96-99  a declared length over the cap is refused
  before the body is read
backend/README.md:102-116 "Bounding one blob": the cap, the Compose
  variable, /server/info, the proxy's limit; not the swallow size
```

After `T048` a device refuses a picture over the published cap before
sealing it, so the over-cap upload that still reaches the server is a
picture sealed before the cap was lowered (README: "refused with
**413** on its upload, for good"). With the cap lowered from 100MB to
50MB and the swallow size at 11MB, a 60MB picture sealed earlier is
refused before its body is read, Tomcat discards 11MB of it and resets
the connection, and the device never sees the 413 that would have
ended it.

## Why not a widening of D042

`D042` is the proxy's body limit: a limit outside the server, which
the server cannot see or set, so a document telling the operator is
its whole remedy, and its failure is a bodiless 413 that marks a
picture too large for good. This one is the server's own setting: it
can follow the cap in code, with no operator told anything, and its
failure is the opposite one, a reset retried forever. The two meet in
the README section, which either task may touch; the fix here is the
server's.

## Open questions

- Derive it (the server sets Tomcat's swallow size from the cap plus
  the framing at start, a `WebServerFactoryCustomizer` over
  `AttachmentProperties`), or document it (the README says to move
  both, and a check at start refuses a cap above the swallow size).
  The default: derive it, since the rule is mechanical and the server
  owns both numbers.

# Goal

An upload over the per-blob cap is refused with the JSON 413 at any
cap an operator can set, and nothing about it is left to the operator
to keep in step.

# Acceptance Criteria

- An integration test with the cap raised past 11MB (say 20MB): an
  upload that declares a length over the cap and sends its body gets
  the JSON 413 `blob_too_large`, not a reset. Red on `T048`'s tip.
- The swallow size still has a bound (the cap plus the framing), not
  unlimited.
- `application.yml`'s comment and `backend/README.md`'s "Bounding one
  blob" say how the swallow size follows the cap (or, if documented
  instead, that both move together).
- `cd backend && ./gradlew test` passes.

# Evidence

- `T048`'s `40-log.md`, review, "Findings to file", 2026-09-27
- `backend/src/main/resources/application.yml:22-31, 111`,
  `AttachmentService.kt:96-99`, `backend/README.md:102-116` on
  `feat/T048-retry-a-refused-attachment`
- `D042`: the proxy's limit, the neighbour it is kept apart from
- Depends on `T048`: it makes the cap an operator's setting
