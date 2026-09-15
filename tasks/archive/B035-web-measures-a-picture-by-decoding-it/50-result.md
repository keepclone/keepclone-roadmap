# Result

## Commit

```
fix(notes): measure a picture in a browser without decoding it

A browser has no header reader, so the web build learned a picture's
size by decoding a frame: twenty thousand square in a two-megabyte PNG
allocated 1.6 GB and killed the tab before any refusal reached the
user. The browser is asked with its own element now, which reads the
size out of the header and paints nothing. A second cap stands beside
the byte cap, because bytes are not pixels and only the dimensions can
say what a frame would cost.

Closes B035
```

## Summary

`AttachableImage` measured with `ui.ImageDescriptor` and, where an engine
has no such reader, by decoding a frame. The browser is the only engine
that takes the second path, so every picture attached in a tab was
rasterised to read two integers — and a picture small on disk and huge in
pixels took the tab down before it could be refused.

The fallback is now split behind the conditional import this tree already
uses three times. The browser half measures with an `HTMLImageElement` on
a blob URL: the browser reads the size out of the picture's own header,
and an element that never enters a document is never painted, so no frame
is decoded anywhere. The non-web half keeps today's decode for an engine
that loses its reader, which is no engine this app ships on.

Beside it, `AttachableImage.maxPixels` — 2^26 pixels, one 256 MiB frame —
refuses a picture that no device would hold, with the reason that already
tells the user to pick a smaller one.

## Changes

```yaml
frontend/lib/notes/domain/attachable_image.dart:
  - measureByDecoding and _decodedSize left the class for the conditional
    import; _measure now passes the sniffed mime to the half it selects.
  - maxPixels, and the fourth step of the describer's order that applies
    it after the measurement and before the object exists.
frontend/lib/notes/domain/picture_size_native.dart: |
  new. The decode, unchanged in behaviour, as measurePictureSize.
frontend/lib/notes/domain/picture_size_web.dart: |
  new. The <img> on a blob URL: load, naturalWidth/naturalHeight, error
  as a refusal, the URL revoked either way, and never decode().
frontend/test/notes/attachable_image_test.dart:
  - the pixel cap, driven over and exactly at it.
  - the fallback's three tests now name the fallback rather than the
    browser, and call the moved function.
frontend/doc/architecture/attachments.md:
  - the describer's order gains its fourth step and the two caps, with
    what Keep does instead and why this app cannot.
  - a table of what measures a picture on each engine.
  - the ImageDescriptor trap now ends in the browser's own element, and
    binds the two new files.
```

## Tests

```yaml
baseline: analyze clean, +2642 all passed, before the first edit
cd frontend && fvm dart format .: 1 file changed, no diff after
cd frontend && fvm flutter analyze: No issues found
cd frontend && fvm flutter test: +2644 All tests passed
cd frontend && fvm flutter build web --no-web-resources-cdn: built
cairn arch check: no findings
cairn adr check: no findings
roady task check: no findings
greps:
  instantiateImageCodec in frontend/lib: only picture_size_native.dart
  measureByDecoding in lib, test and docs: nothing
  maxPixels: the constant, its check, two tests, one doc page
```

The two new VM tests carry the claim twice over: a PNG whose `IHDR` is
rewritten to 20000 by 20000 is refused as `tooLarge`, and one rewritten
to exactly 8192 by 8192 is described — bytes that could not be decoded at
that size, so a passing test is itself the proof that measuring never
decoded them.

**The browser half is unproven.** A stack of this branch's own came up
on 9091/8091 and the app served from the web image loaded and rendered
its sign-in screen, so the build carrying `picture_size_web.dart` boots
in a browser and the compile above is not the only thing standing behind
it. The attach path is behind the sign-in gate, and reaching it means
creating an account and entering a passphrase, which this agent does not
do — so the `<img>` measurement itself was never exercised. The gate's
last line is therefore **not met**, and the reviewer should run it:
bring the stack up as the plan says, sign in, add an image to a note.
The stack was taken down with `-v`.

## Documentation

`frontend/doc/architecture/attachments.md` owns both facts: the measuring
path per engine, and the two caps. The class doc carries the reasoning
for the number, because that is where the constant is. Nothing else in
the repository described the measuring path, so nothing else changed;
`doc/architecture/records.md` still owns what makes an attachment entry
refusable on the record, which this task did not touch.

## Follow-up

- A picture a sibling device attached over the cap is still drawn as it
  is today. The cap is an attach-time refusal, not a drawing-time one,
  and the exposure predates this task — named in the plan's Boundaries.
- Whether the web half deserves a test platform of its own
  (`fvm flutter test --platform chrome`, a `doc/toolbox.md` row) is the
  maintainer's call; the plan ruled it out of this task.

## Verified by the maintainer, 2026-09-16

On a stack of the driving session's own built from this branch (web on
9091, API on 8091), the maintainer created an account in Brave, opened a
note and added a picture of about 14 MB. It appeared in the note. That is
the browser's own element measuring a picture, the one claim the gate
above left unproven.
