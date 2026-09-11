# Result

## Commit

```
feat(notes): put a photograph or a picture from the gallery on a note

The add sheet's first two entries did nothing but open the
placeholder dialog. Everything under them already existed -- blobs
are stored, moved, named on the record and drawn -- so what was
missing was the step that turns a gesture into bytes.

A picture comes in through a port: `image_picker` is named in one
adapter and nowhere else, a declined permission arrives as this
project's own refusal, and a picked picture is judged on its own
bytes -- size, then type sniffed from the magic bytes, then the
dimensions the record requires -- before anything is sealed. One
refusal does not cost the others in a multi-picture pick.

Closing the note mid-pick had to be made safe for it: the session
remembered only its newest write, which was enough while every
write was a keystroke and wrong the moment one takes seconds.

Take photo is left out of the sheet where the platform has no
camera, rather than offered and allowed to throw.

Closes F072
```

## Summary

The two picture entries of the editor's add sheet now work, from the camera
and from the gallery, offline, with the bytes sealed locally and delivered at
the next flush. Four seams, inward:

```text
DeviceImageSource  notes/data    the adapter, and the one file that names
  implements                     image_picker
NoteImageSource    notes/domain  the port: bytes in, ImageSourceDenied for a
                                 refusal

AttachableImage.from  notes/domain  size -> type -> dimensions, or
                                    ImageRefused with a reason

EditorSession.attachImage  notes/domain  describe, seal, reference, as one
                                         tracked write

NoteEditorScreen + attachPictures  presentation  pick, loop, say what was
                                                 refused
```

A reviewer deciding where to look should start at `editor_session.dart`: the
change with the most reach is not the picker but `_track`, which held only the
last write and now holds every outstanding one — every editor test settles
through it.

**Two places where the plan needed correcting**, both in `40-log.md`: the
per-picture loop moved out of the screen into `attach_pictures.dart` so that
"one refusal does not cost the others" is provable without an account's keys,
and the widened `_track` turned out not to be sufficient on its own for a pick
of several pictures — the settle can land in the gap between two of them, so
the screen hands the whole pick over once through `EditorSession.settleBehind`.

## Changes

```yaml
new:
  frontend/lib/notes/domain/note_image_source.dart: >-
    The port -- `pickFromGallery()` answering a list, `takePhoto()` one or
    null -- and `ImageSourceDenied`, which is what a declined permission is
    above the adapter.
  frontend/lib/notes/domain/attachable_image.dart: >-
    `AttachableImage.from`, which refuses with `ImageRefused` and a reason:
    over `BlobService.maxPlaintextBytes`, or bytes this client cannot draw.
    Sniffs PNG, JPEG, GIF, WebP and BMP from their magic bytes and measures
    through `ui.ImageDescriptor`, which needs no window.
  frontend/lib/notes/data/device_image_source.dart: >-
    The adapter. Bounds the ask at 2560px / quality 88, reads the bytes, and
    maps `camera_access_denied`, `photo_access_denied` and
    `camera_access_restricted` onto `ImageSourceDenied`, leaving every other
    platform failure as it is.
  frontend/lib/notes/presentation/note_editor/attach_pictures.dart: >-
    The per-pick loop and the one sentence it answers with. A `try` inside
    the loop, which is the whole of "one refusal does not cost the others".
  frontend/test/notes/attachable_image_test.dart: the describer's refusals.
  frontend/test/notes/attach_image_test.dart: >-
    the session's attach against a real BlobService, and the two close races.
  frontend/test/notes/attach_pictures_test.dart: the loop and its sentences.

modified:
  frontend/pubspec.yaml: >-
    image_picker ^1.2.1 (the plan said 1.2.3; that is what this SDK pin
    resolves). Four transitive federated packages, and file_selector_linux
    now appears in the tracked generated Linux plugin registration.
  frontend/lib/notes/domain/editor_session.dart: >-
    `BlobService? Function()` asked rather than held, `attachImage`,
    `settleBehind`, and `_track` widened from one slot to the set of
    outstanding writes, each dropping out as it finishes.
  frontend/lib/notes/notes_module.dart: builds the adapter, publishes the port.
  frontend/lib/notes/presentation/note_editor/note_editor_screen.dart: >-
    the two arms, the two denial sentences, the snackbar, `_hasACamera`
    feeding `omittedAdditions`, and the session's blob pipeline read off the
    module captured in `initState`.
  frontend/lib/notes/presentation/note_editor/widgets/add_to_note_sheet.dart: >-
    `takePhoto` and `addImage` are `writes: true`; the doc comment names F074
    and F075 instead of the deprecated F015.
  frontend/test/notes/editor_bottom_bar_test.dart: >-
    the three tests that stated the old read-only and omission truths.
  frontend/test/notes/note_editor_screen_test.dart: >-
    a `FakeImageSource` and eight tests: the two entries reach the device
    instead of the placeholder dialog, a denial says so, backing out says
    nothing, and Take photo is present on a phone and absent on a desktop.
  frontend/linux/flutter/generated_plugin_registrant.cc: generated, tracked.
  frontend/linux/flutter/generated_plugins.cmake: generated, tracked.
```

## Tests

```text
fvm flutter analyze                         No issues found!
fvm flutter test                            All tests passed!  (+2256)
fvm flutter test test/notes/button_names_test.dart   All tests passed!
cairn arch check                            no findings
```

Baseline before the first edit was `+2232` and a clean analyze, so the 24
added tests are the difference. The gate's greps:

```text
image_picker outside its adapter            nothing
grep '^  image_picker:' pubspec.yaml        one line
F015 in add_to_note_sheet.dart              nothing
F074 / F075 in add_to_note_sheet.dart       both
grep -c 'writes: true'                      3
maxPlaintextBytes in lib/notes/             attachable_image.dart only
AttachableImage|pending|MemoryImage in      nothing
  presentation/attachments/ + note_card_metrics.dart
```

**Two tests were checked by removing what they prove**, because a test of a
race that passes either way is not a test: the keystroke-behind-a-seal case
fails against the old single-slot `_track`, and the closed-mid-pick case fails
without `settleBehind`.

**Not run, and not runnable here.** The camera path is by hand on a device,
and the Linux build cannot be configured on this machine at all — `pkg-config`
has neither `gtk+-3.0` nor `libsecret-1`, and the generate stops at
`flutter_secure_storage_linux`, which was already a dependency at `main`. What
could be established was: `file_selector_linux` is now in the tracked
`generated_plugins.cmake`, and its `CMakeLists.txt` links `PkgConfig::GTK` and
nothing else — which the Flutter runner already requires, so the plugin adds
no new system dependency. The full by-hand list is in the plan's done gate.

## Documentation

```yaml
frontend/doc/architecture/attachments.md: >-
  "Where the bytes come in" -- the three seams, why the plugin stays behind
  the port, and the order the describer refuses in -- plus a trap:
  `image_picker` throws where there is no camera instead of answering null,
  and why `defaultTargetPlatform` is what decides rather than the plugin's own
  `supportsImageSource`. "What is not here" corrected.
frontend/doc/architecture/editor-screen.md: >-
  the placeholders paragraph, the add sheet's switch, and the read-only rule,
  which now greys three entries rather than one.
frontend/doc/architecture/editor.md: >-
  what closing waits for: every outstanding write rather than the newest, and
  a pick of several pictures as one piece of work. Its "empty means" sentence
  was corrected too -- it still said no title and no body text, which F078's
  attachment clause had already made wrong.
frontend/doc/architecture/scope-and-limits.md: >-
  its attachment paragraph still said the pipeline was built and nothing named
  a blob. Stale since F078 and F070, and this task would have made it say the
  feature does not exist.
frontend/doc/slices/notes/notes.md: >-
  where a picture comes in is this slice's, and the two folders that gained a
  file.
frontend/doc/architecture.md: the attachments row's summary.
left alone:
  - doc/adr/ -- nothing was settled here that the records do not already
    cover. ADR-0014, ADR-0031 and ADR-0034 all hold as written.
  - doc/architecture/records.md -- the entry shape is unchanged; this task
    produces entries that satisfy it.
  - frontend/tool/golden_path_check.py -- neither the local schema nor the
    golden path changed.
```

## Follow-up

```yaml
F079 / F080: >-
  Already filed and untouched: recovering a photograph Android threw away
  while the camera was in front, and a tile for a picture whose seal has not
  finished. Until the second lands, eight photographs appear one at a time
  with nothing on screen saying so.
a dead documentation path: >-
  `frontend/doc/architecture/things-that-bit-us.md` no longer exists, and
  three files still cite it: `note_editor_style.dart`,
  `test/notes/raise_keyboard_on_tap_test.dart` and
  `test/notes/note_editor_screen_test.dart:2187`. The fourth was in a file
  this task edits and was corrected to `testing.md`; the others were left
  rather than widening the diff.
the adapter has no test of its own: >-
  `DeviceImageSource` maps three platform error codes and is proven only by
  the port it implements. Faking `ImagePicker` means implementing the whole
  facade, which is why the port exists; if a fourth code ever matters, the
  cheaper move is a thin seam over `ImagePickerPlatform`.
```
