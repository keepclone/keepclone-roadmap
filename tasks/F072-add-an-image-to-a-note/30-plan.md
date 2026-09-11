# Plan

## Analysis

Everything below the picker exists. `F068` stores blobs, `F069` moves them,
`F078` puts the reference on the record and `F070` draws it. What is missing
is the one step that turns a user's gesture into bytes.

```yaml
frontend/lib/notes/presentation/note_editor/widgets/add_to_note_sheet.dart:
  what: >-
    `NoteAddition` - five entries, each with a label, an icon and a `writes`
    flag. `takePhoto` and `addImage` are `writes: false` today, which is why
    they stay offered on a read-only note. Its doc comment names `F015`.
frontend/lib/notes/presentation/note_editor/note_editor_screen.dart:837:
  what: >-
    `_addToNote` - the exhaustive switch. Four arms fall through to
    `showNotYetImplementedDialog`. Line 870 computes `omittedAdditions`,
    which today only ever holds `checkboxes`.
frontend/lib/notes/domain/editor_session.dart:
  what: >-
    Holds `NoteService` and `LabelService`, watches the note, its labels,
    its copy marks and its attachments, and offers `detachBlob`. `_track`
    (351) records the last write in a single `Future?`; `_settle` (388)
    awaits it and then calls `NoteService.endSession`.
frontend/lib/notes/domain/note_service.dart:418:
  what: >-
    `attach(noteId, NoteAttachment)` and `detach`. `_discardIfEmpty` (518)
    already counts attachments through `holdsContent`, so a note holding
    only a picture is kept.
frontend/lib/sync/domain/blob_service.dart:
  what: >-
    `attach(plaintext) -> ciphertextHash`, reaching nothing - a device with
    no network attaches exactly as one with it. Refuses over
    `maxPlaintextBytes` with `AttachmentTooLarge`, before anything is sealed.
frontend/lib/notes/domain/note_attachment.dart:
  what: >-
    What the reference must carry: hash, mime, and both dimensions for any
    `image/` entry, or the record is refused (ADR-0034).
```

**The race worth knowing about.** `_track` *overwrites* `_lastWrite`. A
keystroke landing while a multi-megabyte seal is still running would make
`_settle` await the keystroke and call `endSession` with the attach still in
flight - and `_discardIfEmpty` reads the attachment count from the database,
so a new note backed out of mid-seal is trashed and the picture lands on a
trashed note. This is the one thing the dismount case turns on.

## Implementation Strategy

Four seams, inward:

```text
DeviceImageSource      notes/data  - the only file that names image_picker.
  implements                         Bounds the ask, reads the bytes, and
NoteImageSource        notes/domain  turns a PlatformException into this
                                     project's own ImageSourceDenied.

AttachableImage.from   notes/domain - size, then type, then dimensions.
                                     Throws ImageRefused with a reason.

EditorSession          notes/domain - attachImage(bytes): describe, seal
  .attachImage                       through BlobService, then reference
                                     through NoteService, tracked as one
                                     write.

NoteEditorScreen       presentation - picks, loops, and says what was
                                     refused.
```

**The order inside `AttachableImage.from` is the design, not an
implementation detail.** Size first, so a 40 MB buffer is never decoded;
then the type, sniffed from the magic bytes rather than trusted from
`XFile.mimeType`, which is unreliable on Android and is what decides whether
this client can draw the thing at all; then the dimensions, which ADR-0034
requires on every `image/` entry and which double as proof the bytes decode.
The cap it checks is `BlobService.maxPlaintextBytes`, never a second copy of
the number.

**`_track` becomes a set.** `_lastWrite` gives way to the outstanding writes,
and `_settle` awaits all of them. It is needed for its own sake - the
overwrite above is a defect the moment a write can take seconds - and it is
what makes closing the note mid-seal safe without the session knowing
anything about attachments in particular.

**Rejected on the way:**

```yaml
a NoteImageAttacher use-case beside the session: >-
  Splits attach from the detachBlob already on the session, for a symmetry
  cost the reader pays and no lifetime benefit - `_settle` already outlives
  the widget tree.
re-encoding every picture in-app: >-
  package:image is seconds of isolate work per photograph and
  flutter_image_compress has no Linux support; both lose alpha, so a PNG
  screenshot gains a black background. The picker's own bounding covers
  Android, where the large files actually are.
trusting XFile.mimeType: >-
  Null or wrong on Android often enough that a wrong `mime` would reach the
  record - and the record is what a sibling device reads.
a pending tile drawn from the picked bytes: >-
  Keep's own behaviour and the better answer, but it needs
  AttachmentGridPlan to plan an entry with no blob address, which is
  F070's geometry under ADR-0031's exact-height test. Filed as its own task
  with the progress indicator it belongs with.
```

## Files to Modify

```yaml
new:
  frontend/lib/notes/domain/note_image_source.dart: >-
    The port - `pickFromGallery()` answering a list, `takePhoto()` answering
    one or null for a cancel - plus `ImageSourceDenied`, the refusal a
    declined permission arrives as.
  frontend/lib/notes/domain/attachable_image.dart: >-
    `AttachableImage` (bytes, mime, width, height) and `AttachableImage.from`,
    which refuses with `ImageRefused` and a reason: over the cap, or a type
    this client cannot draw.
  frontend/lib/notes/data/device_image_source.dart: >-
    The adapter. The one file in the tree that imports image_picker.
  frontend/test/notes/attachable_image_test.dart: the describer's refusals.
  frontend/test/notes/attach_image_test.dart: >-
    the session's attach, and the settle that has to wait for it.

modified:
  frontend/pubspec.yaml: image_picker, added with `fvm flutter pub add`.
  frontend/lib/notes/presentation/note_editor/widgets/add_to_note_sheet.dart: >-
    `takePhoto` and `addImage` become `writes: true`; the doc comment stops
    naming F015 and names F074 and F075 for what is still a placeholder.
  frontend/lib/notes/domain/editor_session.dart: >-
    `BlobService` as a third dependency, `attachImage`, and `_track` widened
    to hold every outstanding write.
  frontend/lib/notes/notes_module.dart: builds the adapter and publishes it.
  frontend/lib/notes/presentation/note_editor/note_editor_screen.dart: >-
    the two arms of `_addToNote`, the platform rule feeding
    `omittedAdditions`, and the SnackBar that reports a refusal.
  frontend/test/notes/editor_bottom_bar_test.dart: >-
    three tests state the old truth - that all five are reportable, that
    four survive an omitted `checkboxes`, and that only `checkboxes` greys.
  frontend/test/notes/button_names_test.dart: >-
    only if the new flow publishes a control it does not already walk.
  frontend/doc/architecture/attachments.md: >-
    a section on where the bytes come in: the port, why the plugin stays
    behind an adapter, and the order the describer refuses in.
  frontend/doc/architecture/editor-screen.md: >-
    its placeholders paragraph, which says attachments behind the plus do
    not exist.
```

## Task Checklist

1. Add the dependency, in the one form the guard accepts:
   `cd <repo>/frontend && fvm flutter pub add image_picker` - an absolute
   `cd` and `fvm`, or the hook refuses it. Then confirm the Linux build
   still configures, which is the one that gains native code.
2. Write `NoteImageSource` and `ImageSourceDenied` in `notes/domain`.
3. Write `AttachableImage.from` with its three refusals in order, against
   `BlobService.maxPlaintextBytes`. Test it first: a picture that passes,
   one over the cap that is never decoded, one whose bytes are not a type
   this client draws.
4. Write `DeviceImageSource` in `notes/data`: the bounded ask, the bytes,
   and the mapping of a declined permission onto `ImageSourceDenied`.
5. Give `EditorSession` its `BlobService` and `attachImage`: describe,
   seal, reference, tracked as one write.
6. Widen `_track` to hold every outstanding write and make `_settle` await
   all of them. Prove the claim the case turns on: **a session closed while
   an attach is still running ends with the picture on the note, and a new
   note holding only that picture is not discarded.**
7. Wire the adapter through `NotesModule`.
8. Flip `writes` on the two entries and rewrite the sheet's doc comment.
9. Wire both arms of `_addToNote`: pick, attach each in turn, and report
   what was refused in one SnackBar. Prove that **one refusal in a pick of
   several does not cost the others**.
10. Compute `omittedAdditions` so that **Take photo is not in the sheet on a
    platform without a camera**, and prove it for both answers.
11. Correct the three `editor_bottom_bar_test` tests that state the old
    read-only and omission truths.
12. Update `attachments.md` and the placeholders paragraph in
    `editor-screen.md`.
13. Run the done gate.

## Boundaries

```yaml
F070's geometry - do not touch:
  - frontend/lib/notes/presentation/attachments/attachment_grid_plan.dart
  - frontend/lib/notes/presentation/attachments/attachment_grid_view.dart
  - frontend/lib/notes/presentation/attachments/attachment_tile.dart
  - frontend/lib/notes/presentation/notes_list/layout/note_card_metrics.dart
  why: >-
    A tile for a picture that has no blob address yet is the follow-up
    task's, and ADR-0031's exact-height test sits on exactly these files.
    This task draws nothing new: a picture appears when its own attach
    commits, through the attachment watch that already feeds the grid.

the blob pipeline - do not touch:
  - frontend/lib/sync/domain/blob_service.dart
  - frontend/lib/sync/domain/blob_envelope.dart
  - frontend/lib/sync/domain/blob_store.dart
  why: >-
    `attach` already refuses over the cap and already reaches nothing.
    Read `maxPlaintextBytes`; add no parameter and no second entry point.

the server's refusal - not here:
  - doc/adr/0028-outbox-gate.md
  - the outbox's classifier, and the held-records screen
  why: F077 owns what happens when the *server* says no. This task owns
       only the refusal that happens in front of the user, before a seal.

the record and its shape - do not touch:
  - frontend/lib/notes/domain/note_attachment.dart
  - doc/adr/0034-attachments-are-a-list-on-the-note-record.md
  why: F078 settled it, including that an `image/` entry carries both
       dimensions. This task produces entries that satisfy it.

_discardIfEmpty and holdsContent - do not touch:
  where: frontend/lib/notes/domain/note_service.dart
  why: >-
    They already count attachments and already keep a note holding only a
    picture. The dismount case is a `_track` defect, and moving the fix into
    the discard rule would hide it.

removal is already built - do not rebuild it:
  where: >-
    `AttachmentViewer`'s bar already drops a reference through
    `EditorSession.detachBlob`, wired at
    `note_editor_screen.dart:805`. The acceptance criterion naming it is
    there because the feature is not finished without it, not because it is
    work.

the three remaining placeholders - leave them:
  - `showNotYetImplementedDialog` stays, for `drawing`, `recording` and the
    more button's `searchInNote`, `copy` and `send`.
  - `NoteAction` is untouched.

no permission library:
  why: >-
    image_picker needs no manifest entry and no runtime request for the
    system photo picker or the camera intent. Adding `permission_handler`
    would buy a dialog nobody asked for and an Android permission the app
    does not hold.

no retrieveLostData: the follow-up task's, named in this plan's Risks.
```

## Definition of done

```sh
cd frontend && fvm flutter analyze                    # no issues
cd frontend && fvm flutter test                       # all green
cd frontend && fvm flutter test test/notes/button_names_test.dart

# the plugin stays behind the adapter
grep -rn "image_picker" lib --include=*.dart | grep -v "^lib/notes/data/device_image_source.dart"   # nothing
grep -n "^  image_picker:" pubspec.yaml               # one line

# the sheet stops citing a deprecated task and names the live ones
grep -n "F015" lib/notes/presentation/note_editor/widgets/add_to_note_sheet.dart  # nothing
grep -n "F074\|F075" lib/notes/presentation/note_editor/widgets/add_to_note_sheet.dart  # both

# the two entries now write: checkboxes plus the two, and nothing else
grep -c "writes: true" lib/notes/presentation/note_editor/widgets/add_to_note_sheet.dart  # 3

# the describer is the only place the cap is read
grep -rn "maxPlaintextBytes" lib/notes/  # only attachable_image.dart

# F070's geometry knows nothing about a picture that has no address yet
grep -rn "AttachableImage\|pending\|MemoryImage" \
  lib/notes/presentation/attachments/ \
  lib/notes/presentation/notes_list/layout/note_card_metrics.dart   # nothing
```

By hand, and not provable by any test in this suite - **the camera path**.
On a connected Android device: Take photo opens the camera app, the picture
lands on the note, and backing out of the camera without taking one leaves
the note unchanged and says nothing. On Linux desktop: Take photo is not in
the sheet, and Add image opens a file chooser. A denial is not on this list
- see the Risks.

## Risks

```yaml
the dimensions read headless: >-
  Reading width and height from encoded bytes has to work under
  `fvm flutter test`, which has no window. If the descriptor route does not,
  the frame-decoding route does, at the cost of decoding a frame. Shows as
  the describer's own test failing on a picture that should pass.

the Linux build: >-
  image_picker reaches Linux through file_selector_linux, which is native
  and changes the CMake the build generates. Shows as a Linux build that no
  longer configures after step 1 - which is why step 1 is on its own.

what Android's bounding actually emits: >-
  `imageQuality` recompresses a PNG as a PNG and most other things as JPEG,
  so the mime after bounding is not knowable in advance. The sniff is what
  decides, and nothing downstream may assume `image/jpeg`.

the widened _track: >-
  `_settle` is what commits a note on close, and every editor test runs
  through it. Shows as unrelated editor tests failing on timing - and the
  `await` of a pre-completed future is a known trap here
  (`frontend/doc/architecture/testing.md`), so an empty set must still
  skip the await entirely rather than await a completed one.

a denial that may never happen: >-
  Android's system photo picker asks for no permission, and the camera
  intent needs none while the manifest declares none - so the denied path
  may be unreachable on a modern device however hard it is poked. It is
  proven with a fake port answering `ImageSourceDenied`, not by getting a
  real device to refuse.

a photograph Android threw away: >-
  The system can kill the app while the camera is in front, and the picture
  is then only reachable through `ImagePicker.retrieveLostData()`. Out of
  scope by decision; its own task. Until it lands, a low-memory kill mid-
  capture loses the photograph silently.

sealing several photographs in a row: >-
  Attaches are sequential, so eight pictures are eight seals one after
  another and the tiles appear one at a time with nothing else on screen
  saying so. Accepted for this task; the follow-up owns the pending tile and
  the progress indicator.
```
