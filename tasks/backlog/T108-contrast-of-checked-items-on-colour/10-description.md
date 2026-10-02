# Check the contrast of checked items and faint icons on coloured notes

# Abstract

On a coloured note the editor draws checked items' text, the checked
section's heading and the faint icons (drag handles, the section's
arrow) in the theme's muted text colour on the note's own colour, and
the colour test checks none of these. On paper they reach about 3.5 to
3.9:1 in dark mode over Keep's dark colours and a derived yellow. Open:
whether a checked item's text owes 4.5:1, or less as a greyed,
struck-through line, the way Keep draws it.

# Context

Found preparing `T098` (its `30-plan.md`, Findings to file, 2), on
2026-09-27. A test gap first; whether it is also a colour gap depends
on the open question below.

```yaml
readers of onSurfaceVariant on the note's fill, at 44dc3fab:
  mobile/lib/notes/editor/widgets/checked_section.dart:31
    `quiet` - the checked section's heading and its items
  mobile/lib/notes/editor/widgets/checklist_row.dart:183, 275, 329, 365
    the row's handle, the checked text (`quiet`), and its glyphs
  mobile/lib/notes/editor/drag/dragging_row.dart:277
    the dragged row's handle
what the test holds:
  mobile/test/notes/colour/note_palette_contrast_test.dart
    onSurface over controlSurfaceOf(fill), eleven swatches, both
    brightnesses; after T098, derived darks at every hue
on paper (T098's plan): onSurfaceVariant (tone 80 in dark) over
  Keep's darks and a derived yellow: about 3.5-3.9:1
```

Keep draws a checked item greyed and struck through, under a
"checked items" heading, on the note's colour — the look this app
follows. The picture tiles' broken glyph is being moved to `onSurface`
by `B110`, and the editor's pill and circle icons by `B198`; this task
is the rest of the `onSurfaceVariant` readers on a coloured note.

## Open question

Is a checked item's text held to 4.5:1?

| | Answer | Then |
|---|---|---|
| a | Yes, it is text a person reads back | The pair misses on paper: `quiet` over a coloured fill moves (e.g. to `onSurface` at an alpha), the struck-through line carrying the "done" |
| b | 3:1, as a de-emphasised line whose strike says the state | The test pins 3:1 for text and glyphs; likely green, to be measured |
| c | No bound; Keep greys it and a checked line is incidental | The test pins only the glyphs at 3:1 (WCAG 1.4.11, non-text), and a comment says why the text is not held |

The glyphs are graphics and owe 3:1 whichever the answer.

# Goal

The colour test states, and checks, the ratio `onSurfaceVariant`
reaches over every note fill the editor paints it on — the eleven in
both brightnesses and the derived darks — at the bound the answer
above settles for text and at 3:1 for the glyphs.

# Acceptance Criteria

- The open question is answered and the answer is in the task before
  the test is written.
- `note_palette_contrast_test.dart` checks `onSurfaceVariant` over
  each fill at the settled bound(s), naming the fill and the ratio on
  failure; a comment names the widgets that read the pair.
- If the answer makes the pair miss, the colour change lands with the
  test and frames of a checked list on a coloured note (light and
  dark) are in `screenshots/` for the veto.
- The mobile gate in `CLAUDE.md` is clean.

# Evidence

- `T098`'s `30-plan.md`, Findings to file, 2; `50-result.md`,
  Follow-up, 2
- `mobile/lib/notes/editor/widgets/checked_section.dart:31`
- `mobile/lib/notes/editor/widgets/checklist_row.dart:183, 275, 329, 365`
- `mobile/lib/notes/editor/drag/dragging_row.dart:277`
