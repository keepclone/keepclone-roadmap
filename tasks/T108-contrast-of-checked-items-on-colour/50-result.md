# Result — T108

## Commit

```text
fix(editor): keep faint icons and quiet text readable on a coloured note

On a coloured note the checked section's count, List item, a kept
copy's line and the bare icons drew onSurfaceVariant: 3.94:1 as text
on Fog in dark, 2.72:1 as an icon on an imported colour moved to the
bound in light. Each now takes the note's fill and draws onSurface
there, as the pills do; Default keeps its inks. A ticked row keeps its
0.65 dim (RFC027, ADR-0033 r10).

Closes T108
```

Committed as `cd29cdd8` on `fix/T108-contrast-of-checked-items-on-colour`
in the executor's worktree, cut from `89a03e26`. Steps the lead's brief took
over: `roady task start` and `roady task review` (no status command was
run here), the store's commit, and filing V8's task (the title and
abstract are under Follow-up).

## Summary

Every quiet reader the editor draws on the note's fill now picks its
ink from a `Color? surface` (the fill, null on Default), as B198's
pills do: `onSurface` on a colour, today's ink on Default. A button
takes it as an enabled-only foreground, so a greyed one keeps the
SDK's faded ink. The ticked row keeps `tickedOpacity` over that ink
(V1). No fill moves; `lib/notes/colour/` and ADR-0033 are untouched.
The colour test's text claim now runs over the eleven as well as the
imported grid and names these readers.

Where to look: `checklist_row.dart` (box, `X`, `+ List item`),
`note_editor_screen.dart` (hands the fill to the title, menu, copy
line and strip), and the new group in `note_editor_colour_test.dart`.

## Acceptance Criteria

| Criterion | Evidence | What it showed |
|---|---|---|
| On a coloured note, light and dark, each reader draws `onSurface`; a ticked row under 0.65; Default keeps today's ink and dim | `note_editor_colour_test.dart`, group "a quiet reader draws the note's text colour". Each claim reads the glyph's painted colour and the product of the `Opacity` widgets above it | Base widgets with the new tests: +34 −7, red on every coloured claim (checklist, Clear title, strip, both brightnesses, and the row in the hand), first at `box` (expected `onSurface`, got `onSurfaceVariant`). Default and greyed green. At the tip: +41, all passed |
| A greyed checklist menu on a coloured note keeps the SDK's faded ink | Same group, "a greyed checklist menu keeps the SDK's faded ink" | Mutation 1 (menu paints `Icon(color: onSurface)` instead of `iconColor`): +39 −2, red in dark and light at this claim |
| Default keeps its ink (the claim can fail) | Same group, Default tests | Mutation 2 (menu `iconColor: onSurface` on Default too): +39 −2, red in dark and light at `menu`. Default frames before and after are byte-identical (`cmp`) |
| The row in the hand draws what the row it lifted draws | "the row in the hand draws the ink of the row it lifted" | Mutation 3 (body does not hand `surface` to `RowHandle`): +38 −3, red at `handle` in both coloured checklist claims and in this one |
| The colour test's text claim covers the eleven and names the quiet readers | `note_palette_contrast_test.dart`: `_anyColour()` yields the eleven, then the imported grid; the test is now "text and the editor's quiet readers on a note of any colour, the eleven or imported, clear 4.5:1"; the file doc names the readers and the ticked row's exception | +13, all passed. Mutation (Fog's dark value `#3A7A90`, reverted): the new claim red with `['Fog at 3.72:1']`; on the base the claim did not iterate the eleven at all |
| `editor.md`'s "The note's colour" says what these readers draw, and why | Two table rows (quiet readers, ticked row) with the menu's and the greyed sub-rows; one paragraph on the quiet readers with the measured ratios; one on the ticked row's exception, citing ADR-0033 r10 | Read |
| Frames light and dark, before and after | 16 frames, listed below | Coloured: box, handle, `X`, `+`, `List item`, the count, the arrow and the copy's line move from the faint grey to the title's ink; the ticked rows move from a grey box to a dimmed `onSurface` box. Default: identical |
| The mobile gate is clean | See Tests | format 0 changed, analyze clean, tests all passed, `cairn arch check` no findings |

### The measure (Strategy 1), worst ratio of each ink as painted

Each reader read off the real `NoteEditorScreen` under `AppTheme`, on
Default, the eleven, `#0000FF` and `#FFFF00`; every reader's ink was the
same on every fill, so the imported grid is that ink composited over
each of B197's fills.

```yaml
                       light: eleven / imported     dark: eleven / imported
before:
  onSurfaceVariant     4.46 Peach / 2.72 #261A0D    3.94 Fog / 3.92 #223300
  ticked box (OSV)     2.50 Peach / 1.88            2.55 Fog / 2.52
  checklist menu       8.51 / 5.44 (black at 87%)   6.71 / 6.67 (white)
after:
  every quiet reader   8.19 Peach / 5.00            5.19 Fog / 5.17
  ticked words, box    3.84 Peach / 2.92 #997733    3.15 Fog / 3.12 #003333
Default, both:         every reader clears its bound, unchanged
```

Text owes 4.5:1 and an icon 3:1. After the change every reader clears
its bound on every fill; the ticked row is RFC027's exception.

### Frames

All in `<store>/tasks/T108-contrast-of-checked-items-on-colour/artifacts-89a03e26/`.
`AppTheme`, Roboto and Material Icons from the pinned SDK, 412×860 at
2x. The checklist has three unticked rows (caret in `Bread`, so its `X`
shows), `List item`, the heading, `Apples` ticked under the greyed
parent `Fruit`, `Coffee` ticked, a kept copy's line and the menu.

```yaml
before-fog-dark.png, after-fog-dark.png
before-coral-dark.png, after-coral-dark.png
before-peach-light.png, after-peach-light.png
before-moved-blue-light.png, after-moved-blue-light.png:  #0000FF, lifted
before-default-light.png, after-default-light.png:  byte-identical
before-default-dark.png, after-default-dark.png:    byte-identical
before-strip-fog-dark.png, after-strip-fog-dark.png: a text note, strip
  open, Aa on; the off marks and Close move to the title's ink
before-title-fog-dark.png, after-title-fog-dark.png: caret in the
  title, its clear control
```

## Changes

```yaml
mobile/lib/notes/editor/widgets/checklist_row.dart:  ChecklistRowView
  and AddListItemRow take surface; the box, the X, the + and its
  words draw onSurface on a fill. ContextRowView untouched
mobile/lib/notes/editor/widgets/checked_section.dart:  the arrow and
  the count, the same
mobile/lib/notes/editor/drag/dragging_row.dart:  RowHandle, the same
mobile/lib/notes/editor/note_checklist_body.dart:  hands its surface to
  every row, the add row, the header and the handle
mobile/lib/notes/editor/widgets/copy_notice_line.dart:  the line, the
  same; "Open the note" untouched
mobile/lib/notes/editor/widgets/checklist_menu.dart:  iconColor
  onSurface on a fill (enabled only, through the SDK)
mobile/lib/notes/editor/note_title_field.dart:  the clear control's
  foreground onSurface on a fill
mobile/lib/notes/editor/widgets/markup_toolbar.dart:  the marks while
  off and Close take an onSurface foreground on a fill; the on-state
  keeps its fill and onSurface, and no foreground
mobile/lib/notes/editor/note_editor_screen.dart:  hands the fill to the
  title, the menu, the copy line and the strip
mobile/test/notes/editor/note_editor_colour_test.dart:  the new group
  (15 tests), the fake's ticked checklist and title
mobile/test/notes/colour/note_palette_contrast_test.dart:  text claim
  over the eleven too; its name and the file doc
mobile/doc/architecture/editor.md:  "The note's colour"
```

## Tests

```yaml
cd mobile && fvm dart format .:      267 files, 0 changed at the tip
cd mobile && fvm flutter analyze:    No issues found
cd mobile && fvm flutter test:       +2439, all passed (15 new). Two
  doc comments in the colour test changed after it; that file alone
  again: +41, all passed
cairn arch check:                    no findings
by hand:  none; no device was held (V9)
```

## Documentation

- `mobile/doc/architecture/editor.md`, "The note's colour": the table
  and two paragraphs, as above.
- Doc comments on every new `surface` field, and on
  `NoteChecklistBody.surface`.
- Left alone: ADR-0033 and `tickedOpacity`'s comment (written on main
  in `7c1c3172`), and `pictures.md` (no reader there changed).

## Follow-up

For the lead to file (V8), `--milestone none`:

- **Title:** Keep a checklist card's boxes visible on a coloured note
- **Abstract:** On a coloured note in the notes list, a checklist
  card's preview draws its boxes in a faint grey (`onSurfaceVariant`)
  on the card's colour. On an imported colour moved to the bound in
  light they fall to about 2.7:1, under the 3:1 an icon owes, so the
  boxes are hard to see. The editor draws them in the note's text
  colour since T108; the card's preview
  (`lib/notes/list/preview/card_preview_view.dart`) still does not.

## Noticed

- "Open the note" on a kept copy's line is the scheme's `primary` on
  the note's fill: 3.93:1 on Fog in dark, 3.09:1 on Peach in light,
  1.88:1 on an imported colour moved to the bound in light, where text
  owes 4.5:1. It is not a quiet reader, and which ink a text button
  takes on a coloured note is a look choice; reported to the lead.
- The checklist menu never drew `onSurfaceVariant`:
  `PopupMenuButton` hands its `IconButton` the ambient icon theme's
  colour, black at 87% in light and white in dark (40-log.md).
