# Draw the editor's pill and circle icons in the colour the contrast test holds

# Abstract

The editor's controls on a coloured note are the app bar's pills
(`_Pill`) and the bottom bar's circles (`_Circle`). Both set
`backgroundColor` to the note's control surface and nothing else, so
the icon takes `IconButton`'s default foreground — `onSurfaceVariant`
in the pinned SDK. The colour test and `controlSurfaceOf`'s doc hold
`onSurface` over that surface at 4.5:1; what the editor actually draws
is `onSurfaceVariant`, which reaches 3.44:1 on Fog in dark.

# Context

Found preparing `B110` (its `30-plan.md`, Risks, "The controls' icons
are not the pair the test pins"), on 2026-09-27.

```yaml
code, at 44dc3fab:
  mobile/lib/notes/editor/note_editor_screen.dart:996-1031  _Pill
  mobile/lib/notes/editor/widgets/editor_bottom_bar.dart:315-347 _Circle
    IconButton.styleFrom(backgroundColor: surface ?? ...) - no
    foregroundColor; Icon(icon) with no colour
  flutter 3.41.9 lib/src/material/icon_button.dart:1083
    the M3 standard IconButton's default foreground: onSurfaceVariant
  mobile/test/notes/colour/note_palette_contrast_test.dart
    onSurface over controlSurfaceOf(fill) at 4.5:1 - the pair the
    controls were meant to draw
onSurfaceVariant over controlSurfaceOf (B110's plan, computed):
  Fog dark: 3.44   Sage dark: 3.69   Sand dark: 3.75   Peach light: 3.95
onSurface over controlSurfaceOf: min 4.53 (Fog, dark) - pinned
```

An icon is a graphic and owes 3:1 (WCAG 1.4.11), which these clear;
the defect is that the test pins a pair nothing draws, and the icons
sit a step quieter than the tile glyph `B110` moves to `onSurface` on
the same fill. Whether Keep draws its editor's icons in the note's
text colour or a quieter one is not checked here; the frames against
Keep on the device answer it.

On a Default note the controls sit on the scheme's
`surfaceContainerHighest`, where `onSurfaceVariant` is Material's own
pairing; the default taken is to leave Default alone, as `B110` does.

Over a derived yellow in dark, `onSurface` on the control misses
4.5:1 at hues 55-75 (`B196`); moving the icons to `onSurface` makes
them readers of the pair `B196` fixes, which is what that task
assumes they are.

# Goal

On a coloured note, the editor's pill and circle icons are drawn in
`onSurface`, the pair the colour test holds over the control surface,
in light and dark; on Default they are unchanged.

# Acceptance Criteria

- `_Pill` and `_Circle` draw their icon in `onSurface` when handed a
  surface, and in the scheme's default when not; widget tests find the
  icon colour on a coloured and a Default note and were seen red on
  today's code.
- The colour contrast test names the pills and circles as readers of
  the `onSurface`-on-`controlSurfaceOf` pair.
- Frames of a coloured note's editor, light and dark, before and
  after, are in `screenshots/` for the veto.
- The mobile gate in `CLAUDE.md` is clean.

# Evidence

- `B110`'s `30-plan.md`: the ratio table (lines 36-43) and Risks
  ("The controls' icons are not the pair the test pins")
- `mobile/lib/notes/editor/note_editor_screen.dart:996-1031`
- `mobile/lib/notes/editor/widgets/editor_bottom_bar.dart:315-347`
- flutter 3.41.9 `lib/src/material/icon_button.dart:1083`
