# Plan — B198

Prepared under the v2.1 lead on 2026-10-18 against `90cdd41f`. Side:
**mobile only**, two private widgets, their tests and one doc table.

## Open to veto

| # | Default taken | Why | The other choice |
|---|---|---|---|
| V1 | Default is unchanged: the icons stay the SDK's `onSurfaceVariant` on `surfaceContainerHighest` | Material's own pairing on its own surface; `B110` left the tile glyph the same way on Default; v2.1 admits no change beyond the fix | `onSurface` on Default too, one ink everywhere, as the old client drew it |
| V2 | A greyed pill or circle keeps today's look: the SDK's `onSurface` at 38%, and no fill | The defect is the enabled ink; a greyed control owes no contrast (WCAG 1.4.11 exempts inactive controls) | The old client's look on a coloured note: `onSurfaceVariant`, the fill kept |
| V3 | The press, hover and focus overlay follows the new ink (`onSurface` at 10% / 8%), which is what `IconButton.styleFrom` does with a foreground colour | One parameter, the SDK's own rule that the overlay follows the content colour; the difference is 10% of a near-identical colour | Keep the overlay on `onSurfaceVariant` with a second style parameter |
| V4 | Each widget picks the ink from its `surface`: null keeps the SDK default, a colour draws `onSurface` | The widget already learns it stands on a coloured note from `surface`; no new parameter, no new caller change | The screen hands an ink down beside `surface` |
| V5 | Only `_Pill` and `_Circle` change | They are the controls on the rung; the bare icons on the note's fill (the formatting strip's marks and Close, the checklist menu, Clear title) read a different pair, the muted ink on the fill that `T108` checks; the formatting strip's on-fill is `F143`'s V5 | Fold the bare icons in now, before `T108` settles what they owe |
| V6 | Frames from a throwaway widget test over the real `NoteEditorScreen` (as `B110`'s), into `artifacts-<sha>/`; a frame beside Keep on a device is owed to the next device batch | The ink is a code-to-test agreement already recorded in ADR-0033; the frames show it reads right, no emulator is held for this task | Device screencaps against Keep, waiting for an emulator |
| V7 | `depends_on` stays empty; B198 does not wait for `B197` | The icons draw `onSurface` on whatever fill they get; neither task needs the other's code. Both edit three shared files on different lines, so the second to land rebases | Land after `B197`, so the frames show the final derived fills |

No row is a signal: nothing a note stores changes, ADR-0033 already
sizes its rung for `onSurface` over it (lines 200-206) and is not
edited, and every default keeps today's look outside the fix.

## Analysis

```yaml
the two widgets, at 90cdd41f:
  mobile/lib/notes/editor/note_editor_screen.dart:1267-1304 _Pill
    Pin, Archive in the app bar (733-752)
  mobile/lib/notes/editor/widgets/editor_bottom_bar.dart:333-367 _Circle
    Add, Colour, Formatting, Undo, Redo (only while rewinding), More
  both: IconButton.styleFrom(backgroundColor: surface ??
        surfaceContainerHighest, shape: ...); Icon(icon, semanticLabel)
  surface: controlSurfaceOf(fill) on a coloured note, null on Default
           (note_editor_screen.dart:722-725, handed to both)
what the SDK draws (flutter 3.41.9):
  icon_button.dart:1076-1084   enabled onSurfaceVariant; greyed
                               onSurface at 38%; selected primary
  icon_button.dart:674-690     styleFrom(foregroundColor: c) sets the
                               enabled ink and derives the overlay from c
  button_style_button.dart:266-274, 382-392
                               a style colour given for "any" state only
                               resolves null when greyed, and null falls
                               to the SDK default: so foregroundColor
                               alone leaves the greyed ink as it is
the pair, held today:
  test/notes/colour/note_palette_contrast_test.dart  onSurface over
    controlSurfaceOf, eleven swatches, both brightnesses; its doc
    speaks of "the icon on a control" and the broken picture glyph
existing widget tests on the controls:
  test/notes/editor/note_editor_colour_test.dart:68-91  fill only
    (_fillOf), coloured and Default; no test reads an icon's ink
  no test under mobile/test pins onSurfaceVariant on a pill or circle
old client (frontend/, frozen):
  lib/core/theme/app_theme.dart:335-375 _actionStyle - enabled
    onSurface, greyed onSurfaceVariant, fill kept on a coloured note
```

## Implementation Strategy

1. In `_Pill` and `_Circle`, the style takes a foreground colour of
   `colours.onSurface` when `surface` is not null, and none when it
   is (V4). Nothing else in the style changes. The greyed state keeps
   the SDK's ink by the fallback in the Analysis (V2); the overlay
   follows (V3).
2. Each widget's `surface` doc says the icon is `onSurface` on it,
   the pair the colour test holds, and why: the rung is sized for it.
3. The contrast test's name and file doc name the editor's pills and
   circles as readers of the pair, beside the broken picture glyph. No
   new loop: the numbers are the ones already checked.
4. `editor.md`'s colour table gets a row for the icons' ink.

Rejected on the way: an `Icon(color:)` (it would also paint a greyed
icon at full ink, V2); an `IconButtonTheme` scoped over the editor
(ADR-0033 rejects a scoped `Theme` there, and it would reach the
sheets' and the formatting strip's buttons); a shared helper in
`NotePalette` (B197 owns that file, and one expression in two widgets
does not need it).

## Files to Modify

```yaml
mobile/lib/notes/editor/note_editor_screen.dart:        _Pill's style and doc
mobile/lib/notes/editor/widgets/editor_bottom_bar.dart: _Circle's style and doc
mobile/test/notes/editor/note_editor_colour_test.dart:  the claims below
mobile/test/notes/colour/note_palette_contrast_test.dart: name and doc only
mobile/doc/architecture/editor.md: "The note's colour" table, one row
```

## Task Checklist

1. Check the assumptions below against the tree; a broken one is a
   line in `40-log.md`.
2. Draw the "before" frames at the base (V6): the editor on Fog and
   Coral in light and dark and Peach in light, every pill and circle
   enabled (Formatting with the caret in the body, Undo and Redo
   showing), and Default in light and dark; `AppTheme.light` and
   `AppTheme.dark`, real Roboto and Material Icons from the pinned SDK.
   A broken picture tile beside them is welcome, so the frame shows
   the icons against the glyph `B110` set.
3. Write the tests first; each claim is about the colour an icon is
   painted in, not a style property:
   - on a coloured note, light and dark, each of Pin, Archive, Add,
     Colour, Formatting, Undo, Redo and More, enabled, paints its icon
     in `onSurface` (red on today's code);
   - on a Default note, light and dark, the same icons paint
     `onSurfaceVariant` (green before and after);
   - on a coloured note, a greyed pill and a greyed circle paint the
     same ink they paint today (green before and after).
4. Strategy 1-2.
5. Strategy 3-4.
6. Draw the "after" frames, same set, into the same `artifacts-<sha>/`;
   name each in `50-result.md` with what it shows. The frame test is
   not committed.
7. Run the Definition of done.

## Boundaries

- **Only the icon's enabled ink moves, and only on a coloured note.**
  The fill (`backgroundColor`), shape, size, tooltip, `semanticLabel`,
  `SayWhyDisabled` and every `onPressed` rule stay as they are, in
  both widgets.
- **Default is untouched** (V1): with `surface` null, the style is
  today's.
- **A greyed control is untouched** (V2): no `disabledForegroundColor`,
  no `disabledBackgroundColor`.
- **`NotePalette` is not edited** (`lib/notes/colour/`): the pair, the
  step and what a hex paints are `B197`'s. No import of the colour
  slice is added to `editor_bottom_bar.dart`.
- **No other button changes** (V5): `MarkupToolbar` (its marks, its
  on-fill, Close), `ChecklistMenu`, the title's Clear button, the
  checklist rows' and checked section's icons (`T108`), the card's
  `_PlayIcon` (`B199`), picture tiles (`B110`, landed).
- **ADR-0033 is not edited**; it already states the pair. `frontend/`
  and `core/` are not touched. No new dependency.
- **The contrast test gains no loop and no numbers**: a name and a
  doc sentence. Its imported-colour tests and `_knownControlMisses`
  are `B197`'s.

## Definition of done

Product checks, from `doc/toolbox.md` and `mobile/CLAUDE.md`:

```bash
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
```

Assumptions about the tree, to check before the first edit:

- `_Pill` is defined and used only in `note_editor_screen.dart`, and
  `_Circle` only in `editor_bottom_bar.dart`.
- Neither the app's theme (`lib/app_theme.dart`) nor any ancestor of
  the editor sets an `IconButtonTheme` or an `IconTheme` colour, so
  the SDK default is what the icons draw today.
- No test under `mobile/test/` reads the ink of a pill or circle icon.
- `editor.md`'s "The note's colour" table is the only doc that says
  what the editor's controls wear on a coloured note, besides
  ADR-0033's prose.
- `B197` has not landed on the base; if it has, its edits to the
  contrast test's doc, `note_editor_colour_test.dart`'s `_surface`
  helper and `editor.md`'s colour section are kept as they are.

## Risks

- **The greyed ink changes with the enabled one**, if the foreground
  is set for every state. The greyed claim in step 3 shows it.
- **A test reads the style and not the paint**, and passes while the
  icon draws something else (an `IconTheme` above, a `color:` on the
  `Icon`). The claims are about the painted colour for that reason.
- **The second of `B197` and `B198` to land meets a textual conflict**
  in `note_palette_contrast_test.dart`'s doc, `note_editor_colour_test.dart`
  and `editor.md`'s colour section. Rebase; neither reverts the
  other's sentence.
- **Keep draws its icons quieter than its text.** The record says one
  ink (`B197`'s description, the old client's theme), but no frame
  against Keep is in hand; the device frame owed (V6) is what would
  show it, and V1-V2 are where the maintainer turns it.

## Noticed

- `_Circle`'s doc says "one permanently filled circle", but a greyed
  circle draws no fill (the SDK's greyed background is transparent):
  the Formatting circle with the caret in the title shows it in
  `B110`'s frames. Left as it is (V2).
- `T108`'s reader list names the checklist rows' and checked
  section's icons but not the other bare icons on a coloured note's
  fill (the formatting strip's marks and Close, `ChecklistMenu`, Clear
  title), which also draw `onSurfaceVariant` there.
