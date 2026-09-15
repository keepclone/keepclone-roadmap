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

Found by the review of `F090` on 2026-09-15. Two directions are half
present already: `_sniff` identifies the five formats by magic bytes, so
the dimensions could be read from each header (PNG IHDR, GIF, BMP, the
WebP chunk, JPEG SOFn) without a decode; or, on web only, an
`HTMLImageElement`'s natural size through `package:web`, which is a
direct dependency since `F090`.

## Open questions

- Header parsing for five formats, on every platform, or the browser's
  own element on web alone. The first removes the platform branch; the
  second is less code and stays web-only.
- Whether a pixel cap belongs beside the byte cap, so that a picture no
  device could draw is refused with a reason rather than attempted.

# Goal

A browser learns a picture's size without decoding it, and a picture too
large in pixels is refused with a reason rather than crashing the tab.

# Acceptance Criteria

- Measuring a picture on web allocates no decoded frame.
- A test drives a small-on-disk, huge-in-pixels picture through the
  measuring path on the VM and gets a refusal, not an allocation.
- `frontend/doc/architecture/attachments.md` describes the measuring
  path once, for every platform.

# Evidence

- `frontend/lib/notes/domain/attachable_image.dart`, `measureByDecoding`
- `frontend/lib/sync/domain/blob_service.dart`, `maxPlaintextBytes`
- the review of `F090`, in its 40-log.md "Review" section
