# Draw the editor's button icons on a coloured note in the note's text colour

# Abstract

On a coloured note, the icons on the editor's top and bottom buttons are
drawn in Flutter's default, quieter secondary text colour instead of the
note's text colour that the colour test checks, so they reach only about
3.4:1 to 4:1 contrast (3.44:1 on Fog in dark) where the test promises
4.5:1. That still meets the 3:1 an icon needs, but the test checks a
pairing nothing draws, and the icons look a step fainter than the
picture tiles' marks on the same note.

# Context

Found preparing `B110` (its `30-plan.md`, Risks, "The controls' icons
are not the pair the test pins"), on 2026-09-27. `B110`'s frames
(`artifacts-941f06ac/editor-waiting-and-broken-fog-dark.png`) show it:
the broken glyph in `onSurface` is brighter than the pill and circle
icons beside it on the same fill.

```yaml
code, at 90cdd41f:
  mobile/lib/notes/editor/note_editor_screen.dart:1267-1304  _Pill
  mobile/lib/notes/editor/widgets/editor_bottom_bar.dart:333-367 _Circle
    IconButton.styleFrom(backgroundColor: surface ?? ...) - no
    foregroundColor; Icon(icon) with no colour
  flutter 3.41.9 lib/src/material/icon_button.dart:1076-1084
    the M3 standard IconButton's default foreground: onSurfaceVariant;
    greyed, onSurface at 38%
  mobile/test/notes/colour/note_palette_contrast_test.dart
    onSurface over controlSurfaceOf(fill) at 4.5:1, "an icon on a
    control" - the pair the controls were meant to draw
  doc/adr/0033-note-colour-is-a-hex-rendered-per-brightness.md:200-206
    the one rung is sized for onSurface over it (4.545:1, Fog, dark)
onSurfaceVariant over controlSurfaceOf (B110's plan, computed):
  Fog dark: 3.44   Sage dark: 3.69   Sand dark: 3.75   Peach light: 3.95
onSurface over controlSurfaceOf: min 4.53 (Fog, dark) - pinned
```

An icon is a graphic and owes 3:1 (WCAG 1.4.11), which these clear;
the defect is that the test and ADR-0033 size the rung for a pair
nothing draws, and the icons sit a step quieter than the tile glyph
`B110` moved to `onSurface` on the same fill. This task makes the code
agree with ADR-0033; the ADR is not edited.

How Keep and the old client draw it. Keep draws a note's text and its
toolbar icons in one ink on every colour, and a greyed icon fades while
its button keeps its place (recorded in `B197`'s description and in
the old client's theme). The old client (`frontend/`, frozen) drew
every editor action in `onSurface`, Default included, and a greyed one
in `onSurfaceVariant` with the fill kept on a coloured note
(`frontend/lib/core/theme/app_theme.dart:335-375`, `_actionStyle`). A
side-by-side frame against Keep on a device is owed to the next device
batch; it is not what this task waits on.

Decided in preparation, open to the maintainer's veto (`30-plan.md`,
"Open to veto"): Default stays as it is, a greyed control keeps its
look, and the task stops at the pills and circles.

Where this stops: the colour pair the icons read (`onSurface` on
`controlSurfaceOf` the fill, over any hex) is `B197`'s; the muted ink
of checked items and faint icons on the fill is `T108`'s; the card's
play mark is `B199`'s.

# Goal

On a coloured note, the editor's pill and circle icons are drawn in
`onSurface`, the pair the colour test holds over the control surface,
in light and dark; on Default, and on a greyed control, they are
unchanged.

# Acceptance Criteria

- On a coloured note, in light and dark, every pill and circle the
  editor draws enabled paints its icon in `onSurface`; widget tests
  show it and were seen red on today's code.
- On a Default note the icons stay the scheme's default
  (`onSurfaceVariant`), and a greyed pill or circle on a coloured note
  keeps today's greyed ink; widget tests hold both.
- The colour contrast test names the pills and circles as readers of
  the `onSurface`-on-`controlSurfaceOf` pair.
- `mobile/doc/architecture/editor.md`'s colour table says what ink the
  pill and circle icons draw on Default and on a coloured note.
- Frames of a coloured note's editor, light and dark, before and
  after, are in the task's `artifacts-<sha>/` for the veto.
- The mobile gate in `CLAUDE.md` is clean.

# Evidence

- `B110`'s `30-plan.md`: the ratio table and Risks ("The controls'
  icons are not the pair the test pins"); its
  `artifacts-941f06ac/editor-waiting-and-broken-*.png`
- `mobile/lib/notes/editor/note_editor_screen.dart:1267-1304`
- `mobile/lib/notes/editor/widgets/editor_bottom_bar.dart:333-367`
- flutter 3.41.9 `lib/src/material/icon_button.dart:1076-1084` and
  `button_style_button.dart:382-392` (a style colour that resolves to
  null for a state falls back to the SDK's default for it)
- `frontend/lib/core/theme/app_theme.dart:335-375`
