# Add an image to a note, from the camera or the gallery

# Abstract

Two of the add-to-note sheet's four placeholders

# Context

`showAddToNoteSheet` already offers **Take photo** and **Add image**, and
both open `showNotYetImplementedDialog` - the sheet was built to show the
editor's shape before the features behind it existed. `F078` makes a note
able to hold an image and `F070` draws it; this is what puts one there.

**This is the attachment feature v2 needs, and the reason drawing and
recording do not follow it there.** v3 imports a Takeout archive with "no
user information lost", and Keep exports drawings as PNG or JPEG - so the
ability to *hold and render an image* carries them. A drawing canvas and an
audio recorder are each comparable in size to the whole foundation and
neither is needed for an import to be lossless.

Split out of `F015` on 2026-09-10. Prepared on 2026-09-11; what the
preparation settled is below.

## What was decided

```yaml
dependency: >-
  `image_picker` (flutter.dev's own, 1.2.3). Gallery on all three targets,
  the system camera app on Android, and no manifest or runtime-permission
  work - which is why no permission library is added with it. The cost is
  four transitive federated packages, and that camera is unsupported on
  Linux.
take_photo_off_android: >-
  Absent, not greyed and not a file chooser. `defaultTargetPlatform` is what
  answers, which reports the host on web - so a phone browser keeps the
  entry and a desktop browser does not, matching what `capture` actually
  does there.
re_encoding: >-
  Bounded at the picker (`maxWidth`/`maxHeight` 2560, `imageQuality` 88),
  which Android honours and which also turns a HEIC pick into something
  Flutter can draw. Nothing is re-encoded in-app: the bytes are then sniffed
  for their type, decoded for their dimensions, and refused if either
  answer is unusable.
multi_pick: >-
  `pickMultiImage` for the gallery, one at a time for the camera. Each
  picture is judged on its own, and one refusal does not cost the others.
where_it_lives: >-
  A port in `notes/domain`, the plugin behind an adapter in `notes/data`.
  No new slice edge.
```

Two pieces are deliberately **not** here and have tasks of their own:
recovering a photograph Android threw away while the camera was in front,
and drawing a tile for a picture whose seal has not finished yet.

# Goal

Let a user put a photograph or a picture from their gallery into a note,
so the first two entries of the add-to-note sheet do what they say.

# Acceptance Criteria

- Choosing **Add image** attaches one or more pictures from the device's
  gallery; choosing **Take photo** attaches one from the camera.
- Both work with the device offline, and each picture is on the note as
  soon as its own bytes are sealed.
- **Closing the note immediately after picking still ends with the
  pictures on it**, and a new note holding only a picture is not
  discarded as empty.
- Both are greyed on a read-only note, the way the sheet already greys
  what writes, and neither opens the not-yet-implemented dialog any more.
- A user can remove an attached image from the note.
- Declining the camera or gallery permission leaves the note unchanged and
  says what happened - it does not fail silently.
- **Take photo is absent where there is no camera** - Linux desktop and a
  desktop browser - rather than offered and failing.
- A picture over the blob cap, or in a format this client cannot draw, is
  refused before anything is sealed and the user is told which. In a
  multi-picture pick the rest are still attached.
- No `image_picker` type reaches `notes/domain` or `notes/presentation`;
  a denied permission arrives there as this project's own exception.
- Every icon-only control this adds carries a `semanticLabel`, and
  `test/notes/button_names_test.dart` passes.
- `add_to_note_sheet.dart`'s own doc comment stops naming `F015`, which is
  deprecated, and names the tasks that own the entries still unbuilt -
  `F074` for the drawing and `F075` for the recording.
- `frontend/doc/architecture/editor-screen.md` stops saying attachments
  behind the plus do not exist.

# Evidence

- `frontend/lib/notes/presentation/note_editor/widgets/add_to_note_sheet.dart`
  - the two entries, and the `F015` reference in its own doc comment
- `frontend/lib/notes/presentation/note_editor/widgets/not_yet_implemented_dialog.dart`
  - what they open today
- `frontend/lib/sync/domain/blob_service.dart` - `attach`, the cap, and
  `AttachmentTooLarge`
- `frontend/lib/notes/domain/editor_session.dart` - `detachBlob`, and the
  `_track`/`_settle` pair the attach has to join
- `F015` - the preparation session this was split out of
