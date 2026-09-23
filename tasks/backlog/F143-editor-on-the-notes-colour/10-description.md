# Draw the editor on the note's colour

# Abstract

The old client painted the whole editor on the note's colour, as Keep
does. Mobile's editor reads no colour: a coloured note opens plain.

# Context

```yaml
mobile/lib/notes/editor/:
  note_editor_screen.dart:233-261  Scaffold and AppBar, no backgroundColor
  note_editor_screen.dart:466-474  app bar pills on surfaceContainerHighest
  widgets/editor_bottom_bar.dart:229-237, :66-73  same fill; Colour
                                         says "not built yet"
mobile/lib/notes/list/theme/note_palette.dart:
  :104  surfaceOf — the card's fill; :130 controlSurfaceOf, no caller
frontend/.../note_editor/note_editor_screen.dart:396-414
  Scaffold(backgroundColor: noteColour); app bar and strip follow it
frontend/.../note_editor/widgets/reordering_line.dart:56-58
  a lifted line carries noteColour over the lines it passes
```

`F132` (ready) lifts a checklist row on the scaffold's colour, "the
editor has no note colour yet": this lands after it and moves that row.

Open: does the editor's Colour button come in here, or stay its own
task? Do the controls take `controlSurfaceOf` (closing `T058`)?

# Goal

An open note wears its colour edge to edge, in light and in dark.

# Acceptance Criteria

- Body, app bar and strip take `surfaceOf(note.colour, brightness)`,
  Default the scheme's; a colour pulled while open repaints.
- A lifted checklist row carries the note's colour (`F132`'s surface).
- Widget tests, red first: Coral paints Coral's light and dark values,
  Default the ground; a rendered picture per mode goes to the maintainer.
- `fvm dart format`, `fvm flutter analyze`, `fvm flutter test` clean.

# Evidence

The lines above at `8b8dcf1`; `F132`'s plan, surface row; `ADR-0033`.
