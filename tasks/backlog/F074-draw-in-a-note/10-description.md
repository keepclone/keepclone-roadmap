# Draw in a note

# Abstract

The third of the add-to-note sheet's four placeholders

# Context

`showAddToNoteSheet` offers **Drawing** and it opens the
not-yet-implemented dialog. Keep gives a note a drawing surface with a pen,
a marker, a highlighter and an eraser, an undo history, and a choice of
backgrounds; a drawing is attached to the note as an image and can be
reopened and edited.

**This is not what makes an import lossless.** Takeout delivers Keep
drawings as PNG or JPEG, so `F072`'s ability to hold and render an image
carries them across. What this task adds is the ability to make a *new*
one - Keep parity, not data preservation - which is why it sits after v2
rather than in it.

Split out of `F015` on 2026-09-10. The foundation it needs (`F068`-`F070`, and `F078`)
is settled; the canvas is not.

# Goal

Let a user draw in a note and come back to edit what they drew, so the
sheet's third entry does what it says.

# Acceptance Criteria

- Choosing **Drawing** opens a canvas, and what is drawn is attached to the
  note and rendered on it.
- A drawing already on a note can be reopened and changed.
- The entry is greyed on a read-only note and no longer opens the
  not-yet-implemented dialog.
- Every icon-only control this adds carries a `semanticLabel`.

# Open Questions

The whole shape of the canvas is open. Preparation is not what settles
this - a design session is.

- **Whether a drawing is editable after the fact**, which decides
  everything else. Keeping strokes as strokes means a second stored form
  beside the rendered image; flattening to pixels makes "reopen and edit"
  a redraw. The acceptance criterion above assumes the first and that
  assumption has not been tested.
- **Which tools**, and whether the app matches Keep's set or a subset.
- **The dependency**, if any, and how it behaves on Android, Linux desktop
  and web.
- **What a drawing costs**, against `F068`'s per-blob cap.

# Evidence

- `frontend/lib/notes/presentation/note_editor/widgets/add_to_note_sheet.dart`
  - the entry, and the `F015` reference in its doc comment
- `F015` - the preparation session this was split out of
- `F072` - which already carries Keep's exported drawings as images
