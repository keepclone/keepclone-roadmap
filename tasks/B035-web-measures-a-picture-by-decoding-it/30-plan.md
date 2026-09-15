# Plan

## Assumptions

Taken in preparation, recommended, not yet confirmed by the maintainer.
Each names what the plan becomes if the answer is no.

```yaml
- id: A1
  assumption: >-
    The browser measures with its own HTMLImageElement, behind a
    conditional import; every other engine keeps ImageDescriptor. No
    per-format header parser is written.
  because: >-
    A picture must be measured by the engine that will later draw it,
    which is what makes the measurement double as proof the bytes
    decode. Flutter's web renderer decodes through the browser's own
    codecs, so the element's answer is that engine's answer. A parser
    for PNG IHDR, JPEG SOFn, GIF, BMP (two header shapes, top-down
    height) and WebP (VP8, VP8L, VP8X) is ~200 lines of fiddly code
    that would admit a well-headed file no decoder ever agreed to.
  if_no: >-
    The parser replaces _sniff and _measureFromHeader on every platform.
    Then the decode is still owed as the drawability proof or the
    "refused here rather than a broken tile everywhere" property is
    given up deliberately, and attachments.md and the class doc both
    change. That is a larger task than this one and should be split.
  decided: >-
    yes, the browser's own element, on 2026-09-16 by the session driving
    the task on the maintainer's instruction.

- id: A2
  assumption: >-
    AttachableImage.maxPixels = 64 * 1024 * 1024 (2^26 px = one 256 MiB
    RGBA frame), refused as ImageRefusal.tooLarge after the measurement
    and before the object exists.
  because: >-
    The cap has to be a number with a derivation, and the decoded frame
    is what the device pays. 128 MiB clears every picture this app's own
    pickers produce (Android is bounded to 2560px = 6.5 MP) and every
    5K screenshot (14.7 MP) and 24 MP camera file, and refuses the
    20000x20000 that motivated the task (400 MP) twelve times over.
    tooLarge rather than a third ImageRefusal value: the enum has two
    members because there are two things a person can do, and the thing
    to do here is pick a smaller picture.
  if_no: >-
    Only the constant and the sentence in the class doc move. A larger
    budget is one line (2^26 px = 256 MiB also admits a 48 MP camera
    JPEG); no cap at all deletes the check and its test and leaves the
    browser half as the whole task, with the tab still killable by a
    picture that fits under 10 MiB.
  decided: >-
    yes, a cap, but at 2^26 pixels (64 MP, one 256 MiB RGBA frame), on
    2026-09-16 by the session driving the task: a 48 MP camera file is a
    picture a user has, and refusing it would surprise where Keep does not;
    the motivating 400 MP is still refused six times over. The maintainer
    may lower it; it is one constant.
```

## Analysis

`frontend/lib/notes/domain/attachable_image.dart` is the whole subject.
`AttachableImage.from` asks three questions in a fixed order — bytes
against `BlobService.maxPlaintextBytes`, then `_sniff` for the type,
then `_measure` for the dimensions ADR-0034 requires of every `image/`
entry. `_measure` tries `_measureFromHeader` (`ui.ImageDescriptor`) and
catches `UnsupportedError` to fall back to `measureByDecoding`, which
goes through `ui.instantiateImageCodec` and `getNextFrame`.

The browser is the only engine that takes that fallback:
`ImageDescriptor.encoded` is a stub on the web that holds the bytes and
throws from the `width` and `height` getters. `attachments.md` writes
this up under "`ImageDescriptor` has no width and no height on the web",
which is also where the "what decides is the `UnsupportedError`, not the
platform" rule lives. Nothing about that rule changes here: only the
body of the fallback does.

Nothing anywhere caps pixels. `BlobService.maxPlaintextBytes` (10 MiB
minus the envelope) is the only bound the attach path has, and pixels
are not bytes: a 2 MiB PNG can declare 400 megapixels.

The tree already answers "which half of the platform am I" three times
the same way — `lib/platform_storage.dart`,
`lib/core/lifecycle/hold_the_closing_tab.dart`, `lib/main.dart` — with
`import 'x_native.dart' if (dart.library.js_interop) 'x_web.dart';` and
a `package:web` + `dart:js_interop` web half. `web: ^1.1.1` is a direct
dependency.

`test/notes/attachable_image_test.dart` drives `from` on the VM and
`measureByDecoding` directly, in a group named "measuring the way a
browser has to" — a name this task makes false.

## Implementation strategy

Split the fallback in two behind the conditional import, and add the
pixel cap to the describer's order.

```text
AttachableImage.from
  bytes over maxPlaintextBytes?          -> tooLarge
  _sniff                                 -> cannotBeDrawn
  _measure
      _measureFromHeader (ui.ImageDescriptor)   every engine that has one
      on UnsupportedError:
        measurePictureSize(bytes, mime)         the conditional import
          _web    an <img> on a blob URL, naturalWidth/naturalHeight
          _native today's decode, unchanged
  width * height over maxPixels?         -> tooLarge          <- new
```

Both measuring paths that ship answer before a frame exists, so the cap
is enforced before any allocation on every platform this app has. The
one path where a decode still precedes the cap is the native fallback,
which no shipped engine reaches — say that in the doc rather than
pretending otherwise.

The web half must **not** call `img.decode()`: that forces exactly the
decode this task removes. It sets `src` to a blob URL, waits for `load`
or `error`, reads `naturalWidth`/`naturalHeight`, and revokes the URL in
a `finally`. It takes the sniffed `mime` because a blob URL's type is
the Content-Type the element reads, and the answer is already in hand;
the native half ignores the argument and says so.

Shapes rejected on the way:

- **A per-format header parser** — A1.
- **A third `ImageRefusal` value for the pixel cap** — the enum is two
  because there are two answers a person can act on, and this one is
  "pick something smaller". `attach_pictures.dart` then needs no change.
- **Deleting the decode fallback once the web has its own half** — it
  costs one small file and is the only thing standing between a future
  engine that loses `ImageDescriptor` and an app that attaches nothing.
- **`ImageDecoder` (WebCodecs) instead of an `<img>`** — narrower
  browser support for no gain; both read the header and neither paints.
- **Testing the web half on `--platform chrome`** — a second test
  platform is a workflow change and a `doc/toolbox.md` row, which is the
  maintainer's call and not this task's.

## Files to modify

```yaml
frontend/lib/notes/domain/attachable_image.dart:
  why: >-
    The conditional import replaces the inline decode; maxPixels and its
    check join the describer's order; measureByDecoding leaves the
    class, so the doc comments about the fallback move with it.
frontend/lib/notes/domain/picture_size_native.dart:
  why: new. Today's _decodedSize/measureByDecoding, as measurePictureSize.
frontend/lib/notes/domain/picture_size_web.dart:
  why: new. The <img> read, package:web and dart:js_interop.
frontend/test/notes/attachable_image_test.dart:
  why: >-
    The pixel-cap claim; the group that says "the way a browser has to"
    is now the native fallback and is renamed to what it tests.
frontend/doc/architecture/attachments.md:
  why: >-
    The describer's order gains the cap; the ImageDescriptor trap now
    ends in the browser's own element rather than a decoded frame, and
    it is the page that must say the measuring path once for every
    platform.
```

## Task checklist

1. Establish the baseline: `fvm flutter analyze`, `fvm flutter test`,
   and the two greps in the gate below, before the first edit.
2. Move `measureByDecoding` and `_decodedSize` into
   `picture_size_native.dart` as `measurePictureSize(bytes, mime)`,
   behaviour unchanged.
3. Write `picture_size_web.dart`: the same signature, an `<img>` on a
   blob URL, `load`/`error`, no `decode()`, the URL revoked either way,
   and a zero or failed load refused as `ImageRefusal.cannotBeDrawn`.
4. Point `_measure`'s `UnsupportedError` branch at the conditional
   import.
5. Add `AttachableImage.maxPixels` and refuse over it in `from`, after
   the measurement.
6. Re-point the existing tests, and add the two claims below.
7. Update `attachments.md`: the describer's order, the trap, and the
   pixel cap beside the byte cap.
8. Run the gate.

### What the tests have to prove

Claims, not recipes — the mechanism is whoever writes them:

- A picture whose header declares more pixels than `maxPixels` is
  refused as `tooLarge`, from bytes small enough that a decode would be
  the only expensive thing in the test.
- A picture at or just under the cap is still described.
- The native fallback still measures a real picture, still refuses bytes
  that do not decode, and still refuses one that fails only after a
  codec exists — the three that exist today, under a name that says
  native fallback rather than browser.
- The order still holds: bytes over the byte cap are refused without
  being sniffed or measured.

These are plain `test` bodies with the binding initialised, not
`testWidgets`: `ui.ImmutableBuffer.fromUint8List` completes on the real
event loop, which a widget test's fake clock never turns
(`frontend/doc/architecture/testing.md#decoding-an-image-needs-testerrunasync`,
which `cairn context` on the test file lists).

## Boundaries

- **`BlobService.maxPlaintextBytes` does not move and is not copied.**
  The pixel cap is a second, independent bound and lives on
  `AttachableImage`; the byte cap stays the blob pipeline's number, read
  and never duplicated.
- **`ImageRefusal` keeps its two members** and
  `notes/presentation/note_editor/attach_pictures.dart` keeps its two
  sentences. No new wording, no new screen state.
- **`_sniff` and its five formats are not touched.** Which types this
  client admits is not this task.
- **`_measure` keeps deciding on the `UnsupportedError`, never on
  `kIsWeb`.** The fallback's body changes; what selects it does not.
- **Nothing on the drawing or record side changes** — `BlobImage`, the
  record's `attachments` validation in `doc/architecture/records.md`,
  the list's layout reservation. A picture that a sibling device
  attached over the cap is drawn exactly as it is today; that exposure
  predates this task and is not in its Goal.
- **Nothing is re-encoded and nothing is downscaled.** The app takes the
  bytes the device handed over (`attachments.md`); a cap refuses, it
  does not resize.
- **No new `pub.dev` dependency**, no new `doc/toolbox.md` row, no
  second test platform.
- **The shared stack is never rebuilt.** A browser check runs against a
  stack of the executor's own.

## Definition of done

Mechanical, from `doc/toolbox.md`, and each line narrow enough that only
this change moves it:

```sh
cd frontend && fvm dart format .                     # no diff
cd frontend && fvm flutter analyze                   # no issues
cd frontend && fvm flutter test                      # all green
cd frontend && fvm flutter build web --no-web-resources-cdn
cairn arch check                                     # clean

grep -rn "instantiateImageCodec" frontend/lib/
#   only frontend/lib/notes/domain/picture_size_native.dart
grep -rn "measureByDecoding" frontend/lib frontend/test
#   nothing: the name left with the fallback
grep -rn "maxPixels" frontend/lib frontend/test frontend/doc
#   the constant, its check, its test and the doc that states it
```

One claim needs a browser, because the web half has no VM proof at all
and F090 is the precedent: a green suite said nothing about the browser.

- **A picture still attaches in a browser, and draws on the note.**
  Against a stack of the executor's own, from the repository root:

  ```sh
  WEB_PORT=9091 BACKEND_PORT=8091 \
      docker compose -p keepclone-mine up --build -d
  docker compose -p keepclone-mine down -v      # -v, when done
  ```

  Driven only through the Claude Chrome extension tools, by tab id
  (`tabs_context_mcp` first; the maintainer's Brave is connected). **No
  operating-system-level keyboard or mouse input, ever**, and the
  machine-wide stack is not rebuilt. The console is what answers whether
  anything threw.

## Risks

```yaml
- risk: >-
    The web picker's file input cannot be driven by the extension, so
    the browser claim cannot be settled.
  shows_as: file_upload finds no input, or the native chooser opens.
  then: >-
    Say so in 40-log.md and in 50-result.md as unproven, with what was
    tried. Do not claim it, and do not reach for OS-level input.

- risk: >-
    A blob URL's <img> load is slower than a header parse on a large
    picture, or a browser decodes eagerly after all.
  shows_as: the attach feels slow in the browser check.
  then: >-
    Note it; it is still bounded by the byte cap and is not the 1.6 GB
    allocation this task removes.

- risk: >-
    The VM test cannot get ImageDescriptor to report a huge size from
    hand-built bytes.
  shows_as: the descriptor refuses to build, so the refusal under test
    is cannotBeDrawn rather than tooLarge.
  then: >-
    The claim is about the cap, not about that constructor: drive the
    cap where the measurement is already in hand rather than weakening
    the claim into one the wrong branch satisfies.

- risk: >-
    A picture between the cap and what a phone can actually decode is
    still accepted, and the note is heavy on a weak device.
  shows_as: nothing here; it is the number being a judgement.
  then: A2's if_no is one line.
```
