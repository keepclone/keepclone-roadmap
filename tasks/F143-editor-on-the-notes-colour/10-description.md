# Draw the editor on the note's colour

# Abstract

The old client painted the whole editor on the note's colour, as Keep
does, and its editor's Colour button opened the palette. Mobile's
editor reads no colour, so a coloured note opens plain, and its Colour
button says "not built yet".

# Context

```yaml
mobile/lib/notes/editor/:
  note_editor_screen.dart:233-261  Scaffold and AppBar, no colour
  note_editor_screen.dart:466-474  app bar pills on surfaceContainerHighest
  widgets/editor_bottom_bar.dart:229-237  the strip's circles, same fill
  widgets/editor_bottom_bar.dart:66-73  Colour -> sayItIsNotBuiltYet;
                                   its comment defers to F112, done
                                   without it
  widgets/note_label_chips.dart:32-37  ActionChip, backgroundColor
                                   transparent - which does not reach
                                   the Material's canvasColor
  drag/dragging_row.dart:31-33     the lifted row on colorScheme.surface
  open_note_editor.dart:1068-1073  setPinned/setArchived via _changed
                                   (command, then refresh); a remote
                                   NoteChanged reconciles (:677-688)
mobile/lib/notes/list/:
  theme/note_palette.dart:139  surfaceOf - the card's fill
  theme/note_palette.dart:165  controlSurfaceOf, no caller (T058)
  widgets/note_colour_sheet.dart:19  showNoteColourSheet: takes a colour,
                                   reports each tap, stays open
  notes_list_screen.dart:381-391  F118's batch bar: the sheet, then
                                   core.setColour per selected note
mobile/lib/core/core_notes.dart:27-28  setColour({noteId, colour})
core/crates/keepclone-core/src/application/editor.rs:643
                                   the open note's Note carries colour
frontend/lib/notes/presentation/note_editor/:
  note_editor_screen.dart:396-414  Scaffold(backgroundColor: noteColour);
                                   the app bar paints nothing over it
  widgets/editor_bottom_bar.dart:285-298  Colour opens
                                   showNoteColourSheet (F014)
  widgets/reordering_line.dart:56-58  a lifted line carries noteColour
frontend/lib/core/theme/app_theme.dart:114-128  chipsWithoutAFill: the
                                   canvasColor trap, solved there
```

ADR-0033 settles the shape (r7, a maintainer call): the colour reaches
body, app bar and strip; both bars paint nothing on a coloured note;
the one visible rung over it (0.07, `controlSurfaceOf`) is the
control's; a scoped `Theme` over the editor is a rejected alternative,
because it would recolour the palette sheet too.

The old client shipped the editor's palette (`F014`), and v2 keeps
everything it shipped. Without it the painting would be untestable
from the editor: only another device could change an open note's
colour.

The sheet and the palette live in the `list` slice, which the editor
may not reach (`list` already reaches `editor`; F136 moved the label
sheet out of `list` for the same reason). They move to a slice of
their own, `colour`, which both reach.

# Goal

An open note wears its colour edge to edge, in light and in dark, and
its Colour button changes that colour from inside the editor.

# Acceptance Criteria

- The editor's scaffold is `surfaceOf(colour, brightness)`, the
  scheme's surface on Default; app bar and strip paint nothing of
  their own on a coloured note; pills and circles wear
  `controlSurfaceOf`; label chips paint no fill.
- The Colour button opens `showNoteColourSheet` with the note's colour
  ticked; each pick sends one `SetColour` for this note (Default
  clears it), the sheet stays open, and the editor repaints on the
  colour the core reports, not the one tapped. A remote colour change
  repaints. A read-only (trashed) note's Colour stays disabled.
- A lifted checklist row carries the note's fill (`F132`'s surface).
- `onSurface` over `controlSurfaceOf` clears 4.5:1 for all eleven
  swatches in both brightnesses, asserted by a test; `T058` closes.
- Palette and sheet live in the `colour` slice; `cairn arch check`
  clean.
- `fvm dart format`, `fvm flutter analyze`, `fvm flutter test` clean.

# Evidence

The lines above at `5b6e62a`; `F014`, `F118`, `F121`; `F132`'s plan,
surface row; `F136`'s placement table; `ADR-0033` r7 and its
alternatives; `f143-editor-colours.png` beside the plan.
