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

Split out of `F015` on 2026-09-10.

# Goal

Let a user put a photograph or a picture from their gallery into a note,
so the first two entries of the add-to-note sheet do what they say.

# Acceptance Criteria

- Choosing **Add image** attaches a picture from the device's gallery;
  choosing **Take photo** attaches one from the camera.
- Both work with the device offline, and the image is visible in the note
  immediately.
- Both are greyed on a read-only note, the way the sheet already greys
  what writes, and neither opens the not-yet-implemented dialog any more.
- A user can remove an attached image from the note.
- Declining the camera or gallery permission leaves the note unchanged and
  says what happened - it does not fail silently.
- An entry that cannot work on this platform is not offered as though it
  could.
- Every icon-only control this adds carries a `semanticLabel`, and
  `test/notes/button_names_test.dart` passes.
- `add_to_note_sheet.dart`'s own doc comment stops naming `F015`, which is
  deprecated, and names the tasks that own the entries still unbuilt -
  `F074` for the drawing and `F075` for the recording.

# Open Questions

- **The picker dependency.** Nothing in `pubspec.yaml` reaches a camera or
  a gallery today. What it buys and what it costs has to be stated before
  it is added, per the repository rules.
- **Linux desktop and web.** This client ships to three targets from one
  tree and neither of those two has a camera in the sense Android does.
  Whether **Take photo** is absent, disabled, or falls back to a file
  chooser is unsettled.
- **Whether an image is re-encoded before it is sealed.** A modern phone
  photograph is several megabytes, which bears directly on `F068`'s cap.

# Evidence

- `frontend/lib/notes/presentation/note_editor/widgets/add_to_note_sheet.dart`
  - the two entries, and the `F015` reference in its own doc comment
- `frontend/lib/notes/presentation/note_editor/widgets/not_yet_implemented_dialog.dart`
  - what they open today
- `F015` - the preparation session this was split out of
