# Read a picture's size from its header in a browser, not from a decoded frame

# Abstract

A browser decodes a whole picture to learn its size, and a huge one kills
the tab

# Context

`F090` made pictures attachable in a browser: `ImageDescriptor` is a stub
there, so `AttachableImage` measures a picture by decoding a frame
(`measureByDecoding`). That rasterises the full RGBA frame to read two
integers. The only cap on the attach path is the byte cap
(`BlobService.maxPlaintextBytes`, 10 MiB); there is no pixel cap. A
picture that is small on disk and huge in pixels, say 20000 by 20000 in a
2 MiB PNG, allocates about 1.6 GB in the tab before it is refused or
accepted. On a phone browser the tab is killed and no refusal reaches the
user; where the allocation merely fails, the picture is reported as one
that cannot be drawn, for a file every native device measures from its
header. The same bytes are then decoded a second time on first draw.

Found by the review of `F090` on 2026-09-15.

Two properties of what is there now are what any answer has to keep. **A
picture is measured by the engine that will later draw it** — the class
doc and `attachments.md` both say the measurement doubles as proof that
the bytes decode, so nothing reaches the record that every device then
shows as a broken tile. And **what decides is the `UnsupportedError`,
not the platform**: `_measure` asks for the header read and falls back
only when the engine answers that it has no reader.

## Decisions taken in preparation

Both were open questions on this task. Each is an assumption the plan is
written on, and `30-plan.md` carries what changes if it is wrong.

- **A1 — the browser's own element, not a hand-written header parser.**
  What `_measure` falls back to becomes an `HTMLImageElement`'s natural
  size, behind the conditional import this tree already uses three
  times; every other engine keeps `ImageDescriptor`. A parser for PNG,
  JPEG, GIF, BMP and WebP would hand back a size no decoder has agreed
  to, which is the first property above.
- **A2 — a pixel cap belongs beside the byte cap.** `AttachableImage`
  refuses a picture over `maxPixels` (2^26 px, one 256 MiB RGBA frame, so a 48 MP camera file still attaches)
  with `ImageRefusal.tooLarge`, the reason that already tells the user
  to pick something smaller. Google Keep refuses nothing by pixels: it
  takes the original and serves downscaled copies, which its server can
  make because it reads the picture. This server never reads one
  (ADR-0001) and this client re-encodes nothing, so every device decodes
  the original — and a picture the weakest of them cannot decode breaks
  the note everywhere.

# Goal

A browser learns a picture's size without decoding it, and a picture too
large in pixels is refused with a reason rather than crashing the tab.

# Acceptance Criteria

- Nothing in the web build decodes a frame to measure a picture:
  `instantiateImageCodec` is reachable only from the non-web half of the
  measuring path.
- A picture whose header declares more pixels than the cap is refused as
  too large, before anything decodes it and before a byte is sealed —
  driven on the VM.
- Attaching an ordinary picture in a browser still puts it on the note,
  checked against a running web image.
- `frontend/doc/architecture/attachments.md` describes the measuring
  path once, for every platform, and the pixel cap beside the byte cap.

# Evidence

- `frontend/lib/notes/domain/attachable_image.dart`, `measureByDecoding`
- `frontend/lib/sync/domain/blob_service.dart`, `maxPlaintextBytes`
- `frontend/doc/architecture/attachments.md`, "`ImageDescriptor` has no
  width and no height on the web"
- the review of `F090`, in its 40-log.md "Review" section
