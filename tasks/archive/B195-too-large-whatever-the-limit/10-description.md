# Tell the phone a picture is too large, whatever limit the operator sets

# Abstract

A picture over the server's size limit that is itself more than 11 MB
is answered with a dropped connection instead of "too large", because
the web server reads and throws away at most 11 MB of a body the server
refused. Such a picture exists once an operator has set the limit above
11 MB and later lowers it. The phone reads the drop as being offline,
sends the picture again on every sync, and every picture attached after
it on that phone waits behind it.

# Context

Found in `T048`'s review, 2026-09-27 (its `40-log.md`, "Findings to
file"). Re-read on main at `4975b90d` for preparation:

```yaml
backend/src/main/resources/application.yml:21-31:
  server.tomcat.max-swallow-size: 11MB, with the comment that it "has
  to clear keepclone.attachment.max-blob-size with room for the framing"
  and must not be unlimited
application.yml:111  keepclone.attachment.max-blob-size: 10MB
AttachmentService.kt:96-98   a declared length over the cap is refused
  before any of the body is read
AttachmentService.kt:214-216 a body without a true length is read one
  byte past the cap and refused there; the rest is left unread
backend/doc/architecture/api.md:319-323 says the swallow size "is
  raised to clear the cap"; true only while the cap stays under 11MB
backend/README.md "Bounding one blob": the cap, the Compose variable,
  /server/info, the proxy; not the swallow size
```

**Which pictures reach this refusal.** After `T048` a device refuses a
picture over the published cap before sealing it. The over-cap upload
that still reaches the server is a picture sealed under an earlier,
higher cap (README: "refused with **413** on its upload, for good").
Its size is bounded by the highest cap the server ever had, not by
today's. Example: cap 50MB, a 20MB camera photo attached, cap lowered
to 15MB. The upload declares 20MB, is refused before its body is read,
Tomcat throws away 11MB of it and then closes the connection.

**What the phone shows today** (read, not run). The core reads the
drop as unreachable (`core/doc/architecture/attachments.md`, "What each
answer to an upload does"):

```yaml
the sync screen: "Offline. Your changes are saved on this device.",
  later the sentence for a sync that has not worked for a while
the picture's tile: "Not uploaded yet"
later pictures on that phone: "Not uploaded yet"; a failed upload ends
  the pass's uploads, and the oldest owed picture, this one, starts the
  next pass (attachments.md, "A failed upload ends the uploads, not the
  pass")
the network: 11MB or more of it sent again on every sync, for good
```

**What it should show:** the server's JSON 413 `blob_too_large`, which
the core marks for good. The tile reads "Too large to upload", the sync
screen "1 picture is too large for this server. Delete it from its
note.", and the pictures after it go up in the same pass.

Whether the phone's HTTP client reads the 413 before the drop reaches
it is not known: the 413 is sent before Tomcat starts throwing the body
away, and a client that reads while it sends may see it. A client that
reads only after sending everything cannot. `F155` (v2.1) moves uploads
to an Android uploader whose reading is not this client's.

Decided in preparation, as defaults open to veto (`30-plan.md`):

- **The swallow size is the highest cap the server accepts** (`B194`'s
  ceiling), not the cap plus framing as first proposed. A swallow that
  follows today's cap leaves the example above dropped: 20MB is more
  than 15MB plus any framing.
- It is set in `application.yml`, held to `B194`'s ceiling by a test.
  Nothing for the operator to set or keep in step.
- Server only. The core already marks a 413 `blob_too_large` for good.

## Why not a widening of D042

`D042` is the proxy's body limit: a limit outside the server, which
the server cannot see or set, so a document telling the operator is
its whole remedy, and its failure is a bodiless 413 (`B234`: sent
again on every sync). This one is the server's own setting, and its
failure is a dropped connection. The two meet in the README section;
the fix here is the server's.

# Goal

An upload refused as over the per-blob cap reaches the client as the
JSON 413 `blob_too_large`, at any cap the server starts with and for
any body up to the highest cap it accepts, and nothing about it is left
to the operator to keep in step.

# Acceptance Criteria

- With the cap raised past 11MB, an upload that declares a length over
  the cap and sends its whole body gets the JSON 413 `blob_too_large`,
  read by a client that reads only after sending.
- With the cap lowered, an upload more than 11MB over it gets the same
  answer, whether it declares its length or not.
- The swallow size has a bound, no lower than the highest cap the
  server accepts and not unlimited.
- `application.yml`'s comment, `backend/doc/architecture/api.md` and
  `backend/README.md`'s "Bounding one blob" say what the swallow size
  is, why, and that the operator sets nothing for it.

# Evidence

- `T048`'s `40-log.md`, review, "Findings to file", 2026-09-27
- `backend/src/main/resources/application.yml:21-31, 111`,
  `AttachmentService.kt:96-98, 214-216`,
  `backend/doc/architecture/api.md:319-323` at `4975b90d`
- `core/doc/architecture/attachments.md`, "What each answer to an
  upload does" and "A failed upload ends the uploads, not the pass";
  `core/crates/keepclone-sync/src/blobs.rs:251-255` (owed pictures
  oldest first)
- `mobile/lib/sync/sync_words.dart` (the offline sentence, the
  too-large sentence), `mobile/lib/notes/pictures/delivery_mark.dart`
  (the tile's words)
- Tomcat's `maxSwallowSize`: past it the connection is closed instead
  of the body read to its end
- `D042`: the proxy's limit; `B194`: the highest cap
