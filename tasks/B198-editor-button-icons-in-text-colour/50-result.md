# Result — B198

Branch `fix/B198-editor-button-icons-in-the-notes-text-colour`, cut
from `79e74218` and rebased onto main `a5250431` (B197); tip
`b7895fdc`, one commit, committed in the worktree under the lead's
permission. Steps the lead's brief took over: the task's start
and `roady task review` (no roady status command was run here), the
code commit, and this file's store commit (limited to the task's
directory).

## Commit

```text
fix(editor): draw the buttons' icons on a coloured note in its text colour

On a coloured note the pills' and circles' icons took the SDK's
onSurfaceVariant, which reaches only 3.45:1 on Fog in dark, while
the colour test and ADR-0033 size the control step for onSurface.
Each widget now draws onSurface while enabled on a coloured note;
Default and a greyed control keep the SDK's ink. The core slice's
page says why a fake answering Done locks the editor on a tap.

Closes B198
```

## Summary

`_Pill` (Pin, Archive) and `_Circle` (Add, Colour, Formatting, Undo,
Redo, More) set `foregroundColor: colours.onSurface` when `surface` is
not null (V4). `IconButton.styleFrom` applies it only while enabled,
so a greyed control keeps the SDK's `onSurface` at 38% and no fill
(V2), and the press and hover overlay follows the new ink (V3).
Default (`surface` null) gets no foreground: the style is today's
(V1). No other button changes (V5). Look first at the two style lines
and at the new group in `note_editor_colour_test.dart`.

## Acceptance Criteria

| Criterion | Evidence | What it showed |
|---|---|---|
| Coloured note, light and dark: every enabled pill and circle paints `onSurface`; red on today's code | "on a coloured note in dark/light, every enabled one draws onSurface": each of the eight controls checked enabled, then the colour its glyph's `RichText` is painted in. Run with the widgets unchanged | Red on the base, both brightnesses, at Pin (got `onSurfaceVariant`); green after. Mutation 3 (`_Circle` without the foreground) turns it red at Add |
| Default keeps `onSurfaceVariant`; a greyed pill or circle on a coloured note keeps today's greyed ink | "on a Default note …, keeps the SDK's onSurfaceVariant" and "… a greyed pill and a greyed circle keep the SDK's faded ink" (trashed Fog note: Pin, Archive, Add, Colour, Formatting) | Green on the base and after. Mutation 2 (`_Pill` foreground on Default too) red at Pin; mutation 1 (`Icon(color:)`, which also paints a greyed icon) red at Add |
| The contrast test names the pills and circles as readers of the pair | `note_palette_contrast_test.dart` at the tip, over B197's text: the swatch test is now "in light/dark, the editor's pill and circle icons, and a broken picture's glyph, over every swatch clear 4.5:1"; B197's file doc now reads "the icon on a control over it — the editor's pills and circles — is `onSurface` on `controlSurfaceOf` the fill" | Reading `git diff a5250431` on that file: two hunks, a name and a doc phrase; B197's sentences, loops and numbers all kept |
| `editor.md`'s colour table says the icons' ink | "The note's colour": rows `their icon` (Default `onSurfaceVariant (the SDK's)`, coloured `onSurface`) and `greyed` (`onSurface at 38%, no fill` both), plus a paragraph on why | Reading the diff. The paragraph's 3.45:1 (Fog, dark) was measured at the tip with a throwaway test using the contrast test's formula; `onSurface` there is 4.54:1 |
| Frames light and dark, before and after | 14 frames, listed below | Before: the pill and circle icons a step fainter than the broken glyph on the same fill. After: one ink, the glyph's |
| Mobile gate clean | format, analyze, test at the tip | See Tests |

### Frames

Directory:
`{keepclone}/roadmap/tasks/B198-editor-button-icons-in-text-colour/artifacts-05c09371`

```yaml
before-editor-fog-dark.png:     the worst pair (3.45:1); icons fainter
                                than the broken glyph above them
after-editor-fog-dark.png:      icons in the glyph's ink
before/after-editor-fog-light.png
before/after-editor-coral-dark.png
before/after-editor-coral-light.png
before/after-editor-peach-light.png
before/after-editor-default-light.png:  identical by design (V1)
before/after-editor-default-dark.png:   identical by design (V1)
```

Every frame: `AppTheme`, real Roboto and Material Icons, all eight
controls enabled, one broken picture tile. No greyed frame was drawn;
the plan's set has none. The frames stay as drawn at `05c09371`: the
rebase and the fold-ins left the widgets' change as it was.

## Changes

```yaml
mobile/lib/notes/editor/note_editor_screen.dart:
  _Pill: foregroundColor onSurface when surface is set; surface doc
  says the ink and why
mobile/lib/notes/editor/widgets/editor_bottom_bar.dart:
  _Circle: the same; its class doc no longer says "permanently
  filled" (a greyed circle draws no fill)
mobile/test/notes/editor/note_editor_colour_test.dart:
  six claims on the painted ink (coloured, Default, greyed x light,
  dark); _inkOf reads the glyph's RichText colour; the fake answers
  Edit, HoldCaret and ResolveCaret as the core does (a new token per
  hold, CaretAt at the held position for the newest token,
  NoSuchAnchor for an older one), so a tap in the body does not lock
  the editor, and carries canUndo/canRedo
mobile/test/notes/colour/note_palette_contrast_test.dart:
  the swatch test's name and B197's file doc name the pills and
  circles
mobile/doc/architecture/editor.md:
  "The note's colour": two table rows and one paragraph
mobile/doc/slices/core/core.md:
  a trap, "A tap in an editor field locks it under a fake that
  answers `Done`", binding fake_core_client.dart, core_editor.dart
  and open_note_editor.dart
```

## Tests

```yaml
format:  fvm dart format . -> 267 files, 0 changed
analyze: fvm flutter analyze -> No issues found
test:    fvm flutter test -> +2387, all passed at b7895fdc (6 new;
         before the rebase: +2378 at 05c09371, base 79e74218 +2372)
arch:    cairn arch check -> no findings
context: cairn context mobile/test/support/fake_core_client.dart
         lists the new trap
by hand: none; no device step in the plan (V6)
```

## Documentation

`mobile/doc/architecture/editor.md`, the colour table and a paragraph.
`mobile/doc/slices/core/core.md`, one trap: a test fake answering
`Done` to `Edit` or `ResolveCaret` locks the editor on a tap; to
`HoldCaret` it is only logged. ADR-0033 is not edited: it already
states the pair. The SDK's greyed fallback is written where the code
sets it, in both widgets' `surface` doc.

## Follow-up

- A frame beside Keep on a device is owed to the next device batch
  (V6); it is what would show whether Keep draws its icons quieter
  than its text.

## Noticed

- `_Circle`'s doc said "one permanently filled circle", but a greyed
  circle draws no fill. Fixed here, in code this task touches.
- `T108`'s reader list names the checklist rows' and checked
  section's icons but not the other bare icons on a coloured note's
  fill (the formatting strip's marks and Close, `ChecklistMenu`, Clear
  title), which also draw `onSurfaceVariant` there.
