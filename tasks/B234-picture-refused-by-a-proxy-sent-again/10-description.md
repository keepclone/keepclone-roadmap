# Let a picture refused by a proxy, not the server, be sent again once the proxy is fixed

# Abstract

A reverse proxy whose upload limit is smaller than the server's answers
413 with its own page, and the phone takes that for the server's
permanent refusal and marks the picture too large for good. A photo
taken with the app's camera has no original outside the app and the
viewer cannot save it, so it never reaches another device, even after
the operator raises the proxy's limit.

# Context

Found in `D042`'s preparation, 2026-10-13. `D042` tells the operator
to keep the proxy's limit above the server's; this is what happens to
a person's pictures when that advice is missed, and it does not go
away when the proxy is fixed.

v2.1 admits a task found while working it when it loses data, and
this one does: a camera photo marked this way never leaves the phone
it was taken on.

```yaml
read at cec38c62:
  core/crates/keepclone-sync/src/http.rs:207 blob_answer:
    413 -> BlobExchange::TooLarge, whatever the body; the body is not
    read. Record calls already read it: Refusal::code() is None for "a
    body that names none, which a proxy's refusal is" (http.rs:42-55)
  core/crates/keepclone-sync/src/transfer.rs:906-909:
    TooLarge -> blobs::mark_too_large; never sent again
  core/crates/keepclone-sync/src/blobs.rs:194-200:
    only confirm() clears the mark, and it needs the account to have
    stored the bytes, which nothing will now send
  core/crates/keepclone-sync/src/wire.rs:68-70:
    the server's own 413 names "blob_too_large"
  mobile/lib/notes/pictures/picking/device_picture_picker.dart:45-46:
    the camera is a picture source; its file is the app's own
  mobile/lib/notes/pictures/attachment_viewer.dart:12:
    "No share and no save."
  phone's words: the tile "Too large to upload", the sync screen
    "1 picture is too large for this server. Delete it from its note."
```

The person is told to delete a picture the server would accept. A
picture from the gallery can be attached again; a camera photo cannot.

**The fix shape seen in preparation:** a blob 413 whose body does not
name `blob_too_large` is not the server's refusal. The core reads it
as a failed upload, the row stays pending and is sent again on a later
pass, as a 5xx is (`transfer.rs:886-889`). Only the server's own
`blob_too_large` marks a picture for good. No server change: the
server already answers that body.

## Open questions

- **Open, the maintainer's (plan, "Signal"):** what a picture a proxy
  refused does and shows. It reopens `T048`'s rule ("a picture the
  server refused as too large is refused for good", 2026-09-23) for a
  413 the server did not send. The options are sent again with later
  pictures going on (recommended), sent again with later pictures
  held behind it (the fix shape above), the rule kept, or new words on
  the phone.
- **Closed in preparation:** the core can tell the two apart. Every
  blob 413 the server sends names `blob_too_large`
  (`ApiExceptionHandler.kt:108-110`). Its only two throws are in
  `AttachmentService.kt` (96-98, by length; 214-217, by the read).
  The body is a raw stream, so no Spring or Tomcat size limit answers
  413 for it. Tomcat's swallow limit gives a reset, not a 413
  (`B195`). The server sets no header of its own, so the body's code
  is the signal, not a header or a new wire field.

# Goal

A picture the server never refused is not marked too large for good:
once the proxy in front lets it through, it uploads, with nothing the
person has to do.

# Acceptance Criteria

- An upload answered 413 without the server's `blob_too_large` body
  leaves the picture pending and unmarked, and a later pass that is
  answered 201 confirms it.
- An upload answered 413 with `blob_too_large` still marks the picture
  for good, as `T048` left it.
- `core/doc/architecture/attachments.md` and
  `doc/architecture/wire-contract.md` say which 413 marks a picture,
  and `backend/README.md`'s "Bounding one blob" says what a phone does
  behind a proxy below the cap.
- Set by the signal's answer (plan, "Signal"). Under S1: a picture
  sealed after the refused one and under the proxy's limit goes up in
  the same pass. Under S2: it waits until the refused one is through.

# Evidence

- `core/crates/keepclone-sync/src/http.rs:42-55, 207`,
  `transfer.rs:886-889, 906-909`, `blobs.rs:194-200, 246-259`,
  `wire.rs:68-70` at cec38c62, and still at those lines at 106ba3cb
- `backend/.../config/ApiExceptionHandler.kt:108-110`,
  `attachment/AttachmentService.kt:96-98, 214-217` at 106ba3cb
- `mobile/lib/notes/pictures/attachment_viewer.dart:12`,
  `picking/device_picture_picker.dart:45-46`
- `T048`'s description, the maintainer's rule of 2026-09-23
- `D042`'s `30-plan.md`, V1 and the signal it raised

## From D042's review (2026-10-13, the lead)

Passages that hold only for the server's own 413 and need this task's rewrite: core/doc/architecture/application-api.md:485 (TooLarge "the account refused it with a 413"); doc/architecture/wire-contract.md:235-236 and backend/doc/architecture/api.md:309-310 ("A 413 on the same bytes never turns into a 201"); core/doc/architecture/attachments.md:596 (the row label "413 blob_too_large"). In the dropped-connection case the sync pass also ends as unreachable (transfer.rs:646), B211's subject.
