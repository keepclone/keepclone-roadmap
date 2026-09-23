# Draw the editor on the note's colour

# Abstract

The old client painted the whole editor on the note's colour, as Keep
does, and its editor's Colour button opened the palette. Mobile's
editor reads no colour, so a coloured note opens plain, and its Colour
button says "not built yet".

# Context

```yaml
mobile/lib/notes/editor/:
  note_editor_screen.dart:233-261  Scaffold and AppBar, no backgroundColor
  note_editor_screen.dart:466-474  app bar pills on surfaceContainerHighest
  widgets/editor_bottom_bar.dart:229-237  same fill
  widgets/editor_bottom_bar.dart:66-73  Colour -> sayItIsNotBuiltYet;
                                   its comment defers to F112, done
                                   without it
mobile/lib/notes/list/:
  theme/note_palette.dart:104  surfaceOf — the card's fill
  theme/note_palette.dart:130  controlSurfaceOf, no caller (T058)
  widgets/note_colour_sheet.dart:19  showNoteColourSheet: takes a colour,
                                   reports each tap, stays open; its doc
                                   says the editor opens the same sheet
  notes_list_screen.dart:381-391  F118's batch bar: the sheet, then
                                   core.setColour per selected note
mobile/lib/core/core_notes.dart:27-28
  setColour({noteId, colour}) -> Command.setColour; absent colour is
  the palette's Default (ADR-0033)
core/.../application/editor.rs:643  the open note's view carries colour
frontend/.../note_editor/note_editor_screen.dart:396-414
  Scaffold(backgroundColor: noteColour); app bar and strip follow it
frontend/.../note_editor/widgets/editor_bottom_bar.dart:285-298
  the editor's Colour button opens showNoteColourSheet
  (note_editor/widgets/note_colour_sheet.dart:18) — F014, done
frontend/.../note_editor/widgets/reordering_line.dart:56-58
  a lifted line carries noteColour over the lines it passes
```

The old client shipped the editor's palette (`F014`), and v2 keeps
everything it shipped, so the Colour button belongs in this task. Its
painting would be untestable from the editor without it anyway: the
only way to change an open note's colour would be another device.

`F132` (ready) lifts a checklist row on the scaffold's colour, "the
editor has no note colour yet": this lands after it and moves that row.

Open for the preparer: do the app bar pills and the strip's circles
take `controlSurfaceOf`? If so, this is `T058`'s caller and its test,
and `T058` closes with this task. If not, `T058` stays open.

# Goal

An open note wears its colour edge to edge, in light and in dark, and
its Colour button changes that colour from inside the editor.

# Acceptance Criteria

- Body, app bar and strip take `surfaceOf(note.colour, brightness)`,
  Default the scheme's; a colour pulled while open repaints.
- The Colour button opens `showNoteColourSheet` with the note's colour
  ticked; each pick sends `core.setColour` for this note (Default
  clears it), the sheet stays open, and the editor behind it repaints
  on the colour the core reports back. Read-only keeps it disabled.
- A lifted checklist row carries the note's colour (`F132`'s surface).
- Widget tests, red first: Coral paints Coral's light and dark values,
  Default the ground; picking Coral in the sheet sends the command and
  repaints. A rendered picture per mode goes to the maintainer.
- `fvm dart format`, `fvm flutter analyze`, `fvm flutter test` clean.

# Evidence

The lines above at `e9f2ba1`; `F014`, `F118`; `F132`'s plan, surface
row; `ADR-0033`.
