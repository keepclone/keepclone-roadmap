# Keep checked items and the editor's faint icons readable on a coloured note

# Abstract

On a coloured note the editor draws a ticked item, the checked
section's heading, `List item`, a kept copy's line and the bare icons
(boxes, handles, the `X`, the section's arrow, the checklist menu,
Clear title, the formatting strip's marks and Close) in a muted ink on
the note's own colour, and no test checks any of them. On paper a
ticked item's words reach about 3.2:1 on Fog in dark and 3.9:1 on Peach
in light, where text owes 4.5:1, and the icons fall to about 2.7:1 on an
imported colour in light, where an icon owes 3:1. A person reading back
a ticked list on a coloured note gets the faintest text in the app.

# Context

Found preparing `T098` (its `30-plan.md`, Findings to file, 2), on
2026-09-27; widened by `B198`'s Noticed (the bare icons) and by reading
the code at `b7895fdc`.

```yaml
muted readers on the note's fill, at b7895fdc:
  text, owes 4.5:1 (mobile/CLAUDE.md, Accessibility):
    a ticked row's words:  onSurface under Opacity 0.65
                           (checklist_row.dart, _Item, tickedOpacity)
    "N checked items":     onSurfaceVariant (checked_section.dart)
    "List item":           onSurfaceVariant (checklist_row.dart)
    a kept copy's line:    onSurfaceVariant (copy_notice_line.dart)
  icons, owe 3:1 (WCAG 1.4.11):
    the box:               onSurfaceVariant, under 0.65 when ticked
    the handle:            onSurfaceVariant (dragging_row.dart, RowHandle)
    the X, +, the arrow:   onSurfaceVariant
    checklist menu, Clear title, the formatting strip's marks
    while off, and its Close: the SDK's IconButton default,
                           onSurfaceVariant
  not a reader here:
    the greyed parent copy (ContextRowView, 0.38): an inactive copy
    of a line drawn live above it; WCAG exempts inactive components
what the colour test holds today:
  onSurface on controlSurfaceOf(fill), the eleven, both brightnesses;
  onSurface on the fill and on the control over B197's imported grid
on paper (tone = L*, so each ink's luminance is exact):
  ticked words, onSurface at 0.65:  Fog dark 3.17, Sage dark 3.28,
                                    Peach light 3.87, Coral light 4.17,
                                    lifted blue light 2.98
  onSurfaceVariant as text:         Fog dark 3.93, Sage dark 4.21,
                                    Sand dark 4.33, lifted blue 2.74
  onSurfaceVariant as an icon:      at least 3.9 on every dark fill;
                                    about 2.7 on imported light fills
                                    B197 moved to the bound
  the ticked box, at 0.65:          Fog dark 2.55, Coral light 2.72
  Default (no colour):              every pair clears its bound
```

Keep draws a ticked item greyed and struck through, under an "N checked
items" heading, on the note's colour — the look this app follows on
Default. Keep's own ratio on a coloured note is not measured here.

The room is the reason a dim cannot simply be lighter. `B197` moves an
imported colour only until `onSurface` on a control clears 4.5:1, so
`onSurface` on such a fill is about 5.0:1, and Fog in dark is 5.18:1: no
visible dim of the text stays above 4.5:1 there. ADR-0033 fixes the
fill and its one rung; T108 changes inks only.

Decided (2026-10-18, by default under the v2.1 lead, open to veto in
`30-plan.md`): a ticked item's words are text and owe 4.5:1, as
`mobile/CLAUDE.md` says for all text and as `tickedOpacity`'s own doc
says ("still content, read back … so it stays readable"). The icons owe
3:1. On a coloured note every reader above draws `onSurface`, undimmed,
the ink `B198` gave the pills and circles; Default keeps today's look.

# Goal

On a coloured note, in light and dark, over the eleven and over any
imported colour, every text the editor draws quietly clears 4.5:1 and
every icon clears 3:1, and tests say so.

# Acceptance Criteria

- On a coloured note, in light and dark, each reader in the Context
  draws `onSurface`, and a ticked row is not dimmed; on Default each
  keeps today's ink and dim.
- A greyed checklist menu on a coloured note keeps the SDK's faded ink.
- The colour test's text claim covers the eleven as well as the
  imported colours, and names the editor's quiet readers.
- `editor.md`'s "The note's colour" says what these readers draw, and
  why.
- Frames of a checklist on a coloured note, light and dark, before and
  after, are in the task's `artifacts-<sha>/` for the veto.
- The mobile gate in `mobile/CLAUDE.md` is clean.

# Evidence

- `T098`'s `30-plan.md`, Findings to file, 2; `50-result.md`,
  Follow-up, 2
- `B198`'s `50-result.md`, Noticed, 2
- `mobile/lib/notes/editor/widgets/checklist_row.dart`
  (`tickedOpacity`, `_Box`, `_Clear`, `AddListItemRow`)
- `mobile/lib/notes/editor/widgets/checked_section.dart`
- `mobile/lib/notes/editor/drag/dragging_row.dart` (`RowHandle`)
- `mobile/lib/notes/editor/widgets/copy_notice_line.dart`
- `mobile/lib/notes/editor/widgets/checklist_menu.dart`
- `mobile/lib/notes/editor/note_title_field.dart` (Clear title)
- `mobile/lib/notes/editor/widgets/markup_toolbar.dart`
