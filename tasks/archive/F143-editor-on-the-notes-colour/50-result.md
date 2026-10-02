# F143 result

## Commit

Committed on `feat/F143-editor-on-the-notes-colour` as `258c3c1`, on 9b01edf:

```text
feat(editor): draw the open note on its colour, and let it change it

A coloured note opened on the plain ground, and the editor's Colour
button said it was not built yet, so a note's colour could only be
changed from the list. The whole screen now wears the colour, as
Keep's editor and the old client's do: both bars paint nothing, the
pills and circles take the palette's one control step, the label
chips lose the canvas fill a chip paints behind itself, and a lifted
checklist row is carried on the note. Colour opens the palette over
the one note and sends each pick as its SetColour; the screen paints
what the core reads back.

The palette and its sheet lived in the list, which the editor may not
reach; they move to a colour slice both reach. controlSurfaceOf had
no caller and an untested contrast claim; it has both now.

Closes F143, Closes T058
```

## Summary

The editor resolves `fill = NotePalette.surfaceOf(colour, brightness)`
once per draw. On a coloured note the Scaffold is the fill, the app
bar is transparent, pills and circles wear `controlSurfaceOf(fill)`,
the chips take no canvas, and the lifted row gets the fill handed
down. Default changes nothing. Colour opens `showNoteColourSheet` with
the note's colour ticked; each pick is `OpenNoteEditor.setColour`,
riding `_changed` like `setPinned`. Palette and sheet moved to the new
`colour` slice, which list and editor reach and which reaches nothing.

## Changes

```yaml
moved:
  lib/notes/list/theme/note_palette.dart -> lib/notes/colour/note_palette.dart
  lib/notes/list/widgets/note_colour_sheet.dart -> lib/notes/colour/note_colour_sheet.dart
  test/notes/list/note_colour_sheet_test.dart -> test/notes/colour/
importers: notes_list_screen.dart, widgets/note_card.dart, the two card tests
editor:
  note_editor_screen.dart: fill and control step; Scaffold, AppBar, _Pill;
    _openColours; fill to NoteChecklistBody
  widgets/editor_bottom_bar.dart: controlSurface, onColour; _Circle fill;
    the F112 "not built yet" gone
  open_note_editor.dart: colour getter, setColour beside setPinned
  note_checklist_body.dart: optional surface, passed to DraggingRow
  drag/dragging_row.dart: surface through _InTheOverlay to RowInHand
  widgets/note_label_chips.dart: Theme(canvasColor: transparent) around the strip
registry:
  doc/slices/colour/{meta.yml,colour.md}: new slice, no edges
  doc/slices/list/meta.yml, editor/meta.yml: edge -> colour (both files)
  doc/slices/README.md row; list.md and editor.md pages
```

## Tests

- `test/notes/colour/note_palette_contrast_test.dart`: `onSurface` on
  `controlSurfaceOf` >= 4.5:1 for all eleven swatches, AppTheme light
  and dark (red at `_controlStep = 0.08`: Fog 4.46).
- `test/notes/editor/note_editor_colour_test.dart` (16): coral light and
  dark ground; Default is the scheme's surface in light and dark; the app bar paints
  nothing; pills and circles on the control step, Default keeps
  `surfaceContainerHighest`; a chip paints no fill, live and trashed;
  a lifted row is carried on the note; Colour opens with the colour
  ticked; one SetColour per pick with Default as null; the sheet stays
  up; the core's read-back is painted, not the tap; trashed: disabled,
  no sheet, nothing sent; a remote NoteChanged repaints.
- `note_editor_screen_test`'s "later unit" test now taps Add > Drawing.
- Every mutation in the plan's table was run and seen red (40-log.md).
- Gate: format 0 changed, analyze clean, `flutter test` +1378 green at 258c3c1,
  arch check with no mobile finding.

Frames (by a throwaway widget test, not committed):
`{keepclone}/screenshots/F143-4b82d19`. Coral in light
and dark, Default in dark and light, Fog in dark, Sand checklist with a
row lifted in light and dark, and the colour sheet open over coral in
light and dark. The bottom bar is in every frame.

## Documentation

- `mobile/doc/architecture/editor.md`: "The note's colour" (the
  role table, the one rung, sheets on the app's surface, pick and
  repaint), a trap "A chip paints the canvas colour, and no chip
  property reaches it", and a paragraph on the fill handed to the row
  in the overlay.
- `mobile/CLAUDE.md` Theming and `doc/architecture/settings.md` name
  the new path.
- ADR-0033 is left as it is: it names the old client's evidence path
  and states the target, which this change meets.

## Follow-up

- Finding for the lead to file: `pictures/attachment_tile.dart:157,179`
  fills the placeholder and the broken tile with
  `surfaceContainerHighest`, which is a grey block on a coloured note.
  Outside this task's boundaries.
- V5 and V6 held as defaults: the markup toolbar's active mark keeps
  `secondaryContainer`, and the sheet's tick does not follow a remote
  change while it is open.

## Device check

```yaml
date:    2026-09-24
by:      the lead's agent
build:   a debug build of main at e6a87a6, APK sha256
         1db3685b2b597c9f6f9ea8ba6c74050a45f133bfbd6bae0cb724d5acd3171cc8
device:  emulator-5554
frames:  {keepclone}/screenshots/checks-e6a87a6
```

- **Colour, then Coral: PASS.** Colour opens the palette over the
  note; Coral paints the whole editor and both bars, and the sheet
  stays up. Frames: `F143-colour-sheet.png`,
  `F143-coral-picked-sheet-up.png`, `F143-editor-on-coral.png`.
