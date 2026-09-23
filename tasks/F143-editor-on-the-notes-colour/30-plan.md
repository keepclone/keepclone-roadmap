# F143 plan: the editor on the note's colour

## Analysis

`OpenNoteEditor` holds the core's `Note` (`colour` included) and
re-reads it after a command (`_changed`, :1186) and on a remote
`NoteChanged` (:677); nothing paints it. Palette and sheet sit in
`list`, which reaches `editor`. ADR-0033 fixes the look: bars paint
nothing on a coloured note, the rung is the control's, no scoped
`Theme` (it would reach the sheets).

## Placement (veto V1)

| option | cost | verdict |
| --- | --- | --- |
| A `editor -> list` edge | the unseen cycle; editor reaches list internals | rejected |
| **B new slice `colour`: `lib/notes/colour/`** | two files move; list and editor both reach it; it reaches nothing | **taken** |
| C beside `lib/app_theme.dart` (`app`) | `app -> list -> editor -> app`, the same unseen cycle | rejected |
| D list hands the editor an `onColour` callback | every pusher must remember it; hides a real edge (F136's C) | rejected |

`colour` owns `mobile/{lib,test}/notes/colour/**`: the palette and the
sheet, flat, both its ports; it reaches no slice. The app's light and
dark stay `app_theme.dart`'s alone.

## Implementation Strategy

Explicit paint, as the old client (`note_editor_screen.dart:396-414`):
the screen resolves `fill = surfaceOf(_editor.colour, brightness)` once
per build and hands it to what paints. Default (null) keeps every role
as today. On a coloured note: `Scaffold.backgroundColor` is the fill;
`AppBar` paints nothing; the strip already has no fill; `_Pill` and
`_Circle` wear `controlSurfaceOf(fill, colours)`; the chips lose the
canvas fill (`frontend/lib/core/theme/app_theme.dart:114-128`: an
`ActionChip`'s `backgroundColor` never reaches the `Material`'s
`canvasColor`); the lifted row takes the fill.

Colour button: `EditorBottomBar` takes an `onColour` callback; the
screen opens `showNoteColourSheet(selected: _editor.colour, onChosen:
_editor.setColour)`. `OpenNoteEditor.setColour(String?)` goes through
`_changed`, as `setPinned`; `colour` getter reads `_note`. The editor
paints only what the core reports; the sheet moves its own tick.

F132 seam: F132 (land first) lifts the row on `colorScheme.surface`
(`drag/dragging_row.dart:33`, "the editor has no note colour yet").
F143 passes the fill down through `NoteChecklistBody` to that one read
(the old client's `reordering_line.dart:56-58` shape); Default is the
scheme's surface, so nothing changes there.

T058: `controlSurfaceOf` gets its callers (pills, circles) and the
contrast test its comment claims; T058 closes with this task.
Rejected: scoped `Theme(surface: fill)` (ADR-0033; misses the chip
canvas too); bars a tone (Fog's icon 4.01:1 in dark, picture col 5).

## Files to Modify

```yaml
move:   list/theme/note_palette.dart, list/widgets/note_colour_sheet.dart
        and test/notes/list/note_colour_sheet_test.dart -> notes/colour/
imports: notes_list_screen.dart, widgets/note_card.dart, two card tests
editor: note_editor_screen.dart (fill, AppBar, _Pill, chips, sheet),
        editor_bottom_bar.dart (onColour, _Circle; F112 comment gone),
        open_note_editor.dart (colour, setColour), note_checklist_body
        + drag/dragging_row.dart (the fill), note_label_chips.dart
tests:  test/notes/colour/note_palette_contrast_test.dart; the editor's
registry: doc/slices/colour/{meta.yml,colour.md}; README row; list and
        editor meta.yml (edge -> colour) and pages
docs:   architecture/editor.md (the note's colour; a trap: block for
        the chip canvas); settings.md, mobile/CLAUDE.md Theming (path)
```

## Task Checklist

- [ ] P0 Rebase onto F132 (F129/F136 if landed); baseline gate + arch.
- [ ] P1 Move palette and sheet into `colour`; registry and pages;
      list suite green, arch check clean.
- [ ] P2 Contrast test (T058), seen red on `_controlStep = 0.08`.
- [ ] P3 Paint: scaffold, app bar, pills, circles, chips, lifted row.
- [ ] P4 Colour button, `setColour`, repaint from the core; read-only.
- [ ] P5 Docs; the gate; every mutation below repeated, seen red.

## Load-bearing tests (each seen red first; the mutation to repeat)

| claim | mutation |
| --- | --- |
| the scaffold is Coral's light value in light, its dark value in dark; Default is the scheme's surface | `surfaceOf(colour, Brightness.light)` always |
| pills and circles on a coloured note wear `controlSurfaceOf`; the app bar paints nothing | keep `surfaceContainerHighest`; app bar on the control step |
| `onSurface` over `controlSurfaceOf` >= 4.5:1, eleven swatches, both brightnesses | `_controlStep = 0.08` (Fog dark 4.46) |
| Colour opens the sheet with the note's colour ticked | seed `selected: null` |
| a pick sends one `SetColour` for this note; Default sends `colour: null` | send on pick and again on close |
| the editor repaints on the core's answer, not the tap (fake reports another colour) | paint the tapped value |
| a remote `NoteChanged` carrying a new colour repaints | read the colour once at open |
| read-only (trashed): Colour disabled, a tap opens no sheet, sends nothing | drop `readOnly ?` on the new callback |
| a lifted row on a coloured note paints the fill | leave `colorScheme.surface` |
| a label chip on a coloured note paints no fill | drop the canvas override |

## Boundaries

- `mobile/lib/notes/editor/**`, the two files' move and its importers,
  the registry and the docs above. Nothing else in `list` changes
  behaviour: the batch bar opens the same sheet, same calls.
- No core change; no command, event or `Note` field is added.
- `frontend/` read-only: cited, never edited or imported.
- `app_theme.dart` untouched: no new role, no scoped `Theme`.
- `surfaceOf`, `controlSurfaceOf`, `_controlStep` and the swatch table
  keep their values; the sheet keeps its behaviour (reports, stays
  open, holds its own tick) and gains no note-colour ground.
- `OpenNoteEditor`'s reconcile and `_MineToo` are not re-shaped:
  `setColour` rides `_changed` like `setPinned`.

## Definition of done

```sh
cd mobile && fvm dart format .                # no changes
cd mobile && fvm flutter analyze              # No issues found
cd mobile && fvm flutter test                 # all green
cairn arch check                              # clean
grep -rn "notes/list/theme\|list/widgets/note_colour_sheet" mobile/  # nothing
grep -n "sayItIsNotBuiltYet(context, 'Colour')" mobile/lib  # nothing
grep -rln "controlSurfaceOf" mobile/lib/notes/editor  # not empty
```

## Open to veto

| # | default taken | alternative |
| --- | --- | --- |
| V1 | new `colour` slice at `lib/notes/colour/` | `lib/theme/` shared with a moved `app_theme.dart` |
| V2 | bars paint nothing; controls the one 0.07 rung (ADR-0033) | bars a tone: rejected by the ADR and the picture |
| V3 | Default in dark: the ground, no hairline (a card's rule, not a screen's) | a hairline under the app bar |
| V4 | sheets (Colour, Add, More) stay on the app's surface | on the note's colour: ADR-0033 rejects it |
| V5 | markup toolbar's active mark keeps `secondaryContainer` | `controlSurfaceOf` there too |
| V6 | the sheet's tick does not follow a remote change while open | re-seed it from the editor |

Picture: `f143-editor-colours.png` here (`f143_editor_colours.py`):
Default, Coral, Sand lifted row, Fog, Fog bars-a-tone, Coral + sheet.

## Risks

- F132 not landed: the lifted-row test has no seam; P0 stops there.
- The move touches F129/F136's files: rebase, never merge by hand.
