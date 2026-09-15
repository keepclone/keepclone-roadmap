# Log

## 2026-09-16 — execution

Baseline before the first edit, on `main` at `2a96b93`: `fvm flutter
analyze` clean, `fvm flutter test` `+2642 All tests passed`,
`instantiateImageCodec` in `frontend/lib/` only in
`attachable_image.dart`, no `maxPixels` anywhere. So every gate line
started where the plan said it would.

**A picture can be made huge without making it exist.** The plan left
open whether a VM test could get a declared size past `ImageDescriptor`
at all (its third Risk). It can: rewrite the `IHDR` width and height of
a real 8x8 PNG and recompute that chunk's CRC — libpng refuses a chunk
whose checksum does not match before it reads the size, so the checksum
is the whole trick — and `ImageDescriptor.encoded` reports 20000 by
20000 from bytes whose `IDAT` holds an 8x8 picture. The same construction
is what makes "a picture of exactly the pixel cap is still described"
mean something: 8192 by 8192 cannot be decoded from those bytes, so the
test passing is itself the proof that measuring never decoded them.

**The browser claim is unproven, and not for the reason the plan
expected.** A stack of this branch's own came up on 9091/8091, the app
served from the web image loaded, and its sign-in screen rendered with
the API's address already in the field — so the build carrying
`picture_size_web.dart` boots in a browser. The attach path is behind
the sign-in gate, and reaching it means creating an account and entering
a passphrase, which is not something this agent does. So the picker was
never reached at all: the plan's first Risk was about `file_upload` not
finding the input, and this stopped two screens earlier. Nothing about
the `<img>` measurement itself was exercised in a browser. What would
settle it is the two-line stack recipe in the plan, then signing in and
adding an image to a note.

**`maxPixels` is 2^26 and not the 2^25 preparation recommended.** The
session driving the task settled it on the maintainer's instruction, so
that a 48-megapixel camera file still attaches; the plan's `decided:`
line on A2 carries the reasoning. One prose sentence under A2's
`because:` still argues the 128 MiB figure and was left as written — the
`decided:` line is what the code follows.
