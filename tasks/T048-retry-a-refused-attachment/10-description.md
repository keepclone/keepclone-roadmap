# Refuse a picture over the server's limit before sealing it

# Abstract

The core refuses a picture larger than a fixed 10 MiB (less the blob
envelope). The server refuses a blob larger than its own configured
maximum, `keepclone.attachment.max-blob-size`. `GET /server/info` does
not publish that maximum, so the core cannot know it. When the two
numbers disagree, the core seals and uploads a picture that the server
then refuses with a 413, and that refusal is permanent.

This task makes the server publish its maximum in `/server/info`
(`max_blob_bytes`), makes the core read it once per open session and
keep it for the account, and makes the core refuse a picture against
that number before sealing it. A 413 then only happens when the
server's number changed after the picture was sealed.

# Context

**The maintainer's rule** (2026-09-23), which this task builds and does
not reopen:

- A picture the server refused as too large is refused for good. No
  retry is offered: the mark stays on the picture (`F116`), `F135`
  lists its note on the sync screen, and the person removes or replaces
  the picture in the editor.
- A full account needs no retry: the core keeps the picture owed and
  uploads it once there is room (507 is room, ADR-0035; `F144` is about
  reading storage sooner on a tap).
- The app refuses a too-large picture before it is uploaded, using the
  server's limit.

So no `Command` reaches a retry, and *Sync now* does not change. The
retry code that exists (`retry_refused_attachments`,
`retry_refused_blobs`, `clear_too_large_marks`) has no caller but two
tests; this task removes its too-large half (plan, V3).

```yaml
backend:
  attachment/AttachmentProperties.kt   maxBlobSize, default 10 MB
    (DataSize: 10 * 1024 * 1024 bytes); application.yml max-blob-size
  attachment/AttachmentService.kt      the 413 (BlobTooLargeException)
  server/ServerInfoController.kt, server/dto/ServerDtos.kt
    registrationOpen, apiVersion, minApiVersion, service; no size
core:
  keepclone-core/src/image.rs
    MAX_BLOB_BYTES = 10 MiB, MAX_PLAINTEXT_BYTES = that less the envelope
  keepclone-core/src/account/attachments.rs  describe_picture
    refuses bytes over MAX_PLAINTEXT_BYTES before anything is sealed
    -> AccountError::AttachmentTooLarge -> Failure::PictureTooLarge
       { size_bytes, limit_bytes }
  /server/info is read only by the shell's Command::ServerInfo, before
    enrolment; an open account never asks it again
shell:
  mobile/lib/notes/pictures/attach_pictures.dart
    PictureTooLarge -> "That picture is too large to attach." (no number)
```

Both numbers are 10 MiB today, so the problem shows only when an
administrator configures a smaller maximum: every picture between the
two numbers is sealed, uploaded and refused.

**The phone's picker shrinks a picture first.** `DevicePicturePicker`
asks `image_picker` for a 2560-pixel edge at quality 88, so a phone's
picture is well under 10 MiB before it reaches the core; on the device
check of 2026-09-24 (build `044e912`) an 11.17 MB gallery picture went
up without a refusal. A device check of this task, or of `F135`, needs a
server whose `keepclone.attachment.max-blob-size` is below the size of a
picked picture.

The server's limit counts the sealed blob (ciphertext and framing). The
core's check counts the picture's bytes, so it compares against the
server's number less the envelope, as it does today with the fixed one.

**Google Keep** refuses an over-size picture at the pick, with a
sentence. The shell already does, for the core's refusal; what moves is
the number the core refuses against.

No message of the application API changes, so the Flutter binding does
not regenerate.

# Goal

A picture the server would refuse as too large is refused on the
device, before it is sealed, against the server's own number.

# Acceptance Criteria

- `GET /server/info` carries `max_blob_bytes`, the server's
  `AttachmentProperties.maxBlobSize` in bytes. A backend test pins it
  for the default (10485760) and for a configured value.
- The core reads `/server/info` once per open session, as the first
  call of the first transfer pass, and keeps the number for the
  account, so it holds offline and across a restart. Until it has read
  one it uses 10 MiB; a server that names none is read as 10 MiB. A
  read that fails keeps the number held, changes no status and does
  not stop the pass, and the next transfer pass asks again.
- `AttachPicture` refuses a picture whose bytes exceed the kept number
  less the envelope, before anything is sealed, answering
  `Failure::PictureTooLarge { size_bytes, limit_bytes }` with that
  limit. A core test sets the fake server's maximum below 10 MiB and,
  after one transfer pass, sees a picture between the two numbers
  refused on the device: no blob row, no upload.
- A 413 still marks the picture `TooLarge` for good; nothing clears the
  mark, and `retry_refused_attachments`, `clear_too_large_marks` and
  the mark-clearing in the engine are gone.
- `doc/architecture/wire-contract.md`, `backend/doc/architecture/api.md`,
  the backend `server` slice's page and registry,
  `core/doc/architecture/attachments.md` and `application-api.md` say
  where the limit comes from, and nothing says the cap is a fixed
  10 MiB.
- No ADR changes and no generated binding file changes. The backend and
  core gates in `CLAUDE.md` are clean.

# Evidence

- The maintainer's rule, 2026-09-23 evening (T048 re-scoped)
- `AttachmentProperties.kt`, `ServerInfoController.kt`, `ServerDtos.kt`
- `image.rs`, `account/attachments.rs` (`describe_picture`),
  `application/messages.rs` (`Failure::PictureTooLarge`)
- `F135`'s device check, 2026-09-24: the picker's bound keeps a phone's
  picture under the fixed cap
- `ADR-0014` (the per-blob cap, stated as a number nowhere in the
  ADR), `ADR-0029` ("new fields on `/server/info` … cost nothing"),
  `ADR-0035` (507 is room, 413 is the bytes)
