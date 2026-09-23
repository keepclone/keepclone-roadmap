# Refuse a picture over the server's limit before sealing it

# Abstract

The core refuses a picture larger than a fixed 10 MiB (less the blob
envelope). The server refuses a blob larger than its own configured
maximum, `keepclone.attachment.max-blob-size`. `GET /server/info` does
not publish that maximum, so the core cannot know it. When the two
numbers disagree, the core seals and uploads a picture that the server
then refuses with a 413, and that refusal is permanent.

This task makes the server publish its maximum in `/server/info`, and
makes the core refuse a picture against that number before sealing it.
A 413 then only happens when the server's number changed after the
picture was sealed.

# What changed (2026-09-23)

This task used to be "Let a refused picture be tried again": a
`Command::RetryRefusedAttachments` sent by *Sync now*, reaching
`Account::retry_refused_attachments`, as the old client's
`retryTooLargeOnce` did. The maintainer ruled it out:

- **A picture the server refused as too large is refused for good.** No
  retry is offered. The mark stays on the picture (`F116`), `F135`
  lists the note on the sync screen, and the person removes or replaces
  the picture in the editor.
- **A full account needs no retry.** The core keeps the picture owed
  and uploads it once there is room (507 is room, ADR-0035; `F144` is
  about reading storage sooner on a tap).
- **The app should refuse a too-large picture before it is uploaded**,
  using the server's limit.

"Sync now retries once per tap" is therefore out of scope, and no
`Command` reaches the retry.

# Context

```yaml
backend:
  backend/src/main/kotlin/com/keepclone/backend/attachment/AttachmentProperties.kt:20
    maxBlobSize = 10 MB (Spring's DataSize: 10 * 1024 * 1024 bytes);
    set in application.yml:111 (max-blob-size: 10MB)
  AttachmentService.kt:96, :214-217   the 413 (BlobTooLargeException)
  server/ServerInfoController.kt, server/dto/ServerDtos.kt
    ServerInfoResponse: registrationOpen, apiVersion, minApiVersion,
    service; no size field
core:
  core/crates/keepclone-core/src/api.rs:155-162
    ServerInfo { registration_open, api_version, min_api_version,
    service }; read only at enrolment (enrolment.rs:548-562,
    application/session.rs:253)
  core/crates/keepclone-core/src/image.rs:44-50
    MAX_BLOB_BYTES = 10 MiB, MAX_PLAINTEXT_BYTES = that less the
    envelope
  core/crates/keepclone-core/src/account/attachments.rs:286-291
    describe_picture refuses bytes over MAX_PLAINTEXT_BYTES before
    anything is sealed -> AccountError::AttachmentTooLarge
  core/crates/keepclone-core/src/application/messages.rs:693
    Failure::PictureTooLarge { size_bytes, limit_bytes }
  account/attachments.rs:247-249, keepclone-sync transfer.rs and blobs.rs
    retry_refused_attachments / retry_refused_blobs: no Command reaches
    them, and after this re-scope none will
```

Today both numbers are 10 MiB, so the problem only shows when an
administrator configures a smaller maximum: every picture between the
two numbers is sealed, uploaded and refused.

**The phone's picker shrinks a picture first.** On the device check of
2026-09-24 (build `044e912`) an 11.17 MB gallery picture uploaded
without a refusal: `DevicePicturePicker`
(`mobile/lib/notes/pictures/picking/device_picture_picker.dart`) asks
`image_picker` for a bounded size and quality, so the picture is under
10 MiB before it reaches the core. A picture that reaches either limit
from the phone is therefore rare, and `F135`'s check could not be
walked. To test this task, or `F135`, on a device, run the server with
`keepclone.attachment.max-blob-size` (`AttachmentProperties.maxBlobSize`)
set below the size of a picked picture.

The limit on the server counts the sealed blob (ciphertext and
framing). The core's check counts the picture's bytes, so it compares
against the server's number less the envelope, as it does today with
the fixed number.

The change touches a wire message (`/server/info`), the backend and the
core's messages, so the bindings regenerate. It stays in the
runs-alone slot.

# Goal

A picture the server would refuse as too large is refused on the
device, before it is sealed, with the server's own number in the
refusal.

# Acceptance Criteria

- `GET /server/info` carries the server's maximum blob size in bytes
  (a snake_case field; the name is settled in the plan), read from
  `AttachmentProperties.maxBlobSize`. A backend test pins it for the
  default and for a configured value.
- The core reads that number and keeps it for the account, so it holds
  offline and across a restart. Until it has read one, it uses the
  built-in 10 MiB.
- `AttachPicture` refuses a picture whose bytes exceed the kept number
  less the envelope, before anything is sealed, answering
  `Failure::PictureTooLarge { size_bytes, limit_bytes }` with that
  limit. A core test sets the fake server's maximum below 10 MiB and
  sees a picture between the two refused on the device, with no blob
  sealed and no upload.
- A 413 still marks the picture `TooLarge` for good; nothing retries it.
- `doc/architecture/wire-contract.md` (or the page that describes
  `/server/info`), `core/doc/architecture/attachments.md` and
  `application-api.md` say where the limit comes from.
- The backend, core and mobile gates in `CLAUDE.md` are clean, and the
  regeneration's collision check prints nothing.

# Evidence

- The maintainer's answer, 2026-09-23 evening (T048 re-scoped)
- `AttachmentProperties.kt:20`, `ServerInfoController.kt`,
  `ServerDtos.kt`
- `api.rs:155-162`, `image.rs:44-50`, `account/attachments.rs:286-291`,
  `messages.rs:693`
- `ADR-0014` (the 10 MiB cap), `ADR-0029` (`/server/info`), `ADR-0035`
  (507 is room, 413 is the bytes)
