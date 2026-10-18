- 2026-10-18 lead: prepared under a lead. V1 (no dim for a checked item on a coloured note) departs from the grey Keep shows; the lead filed it as RFC027 (maintainer required), which blocks T108; frames of the three options are under artifacts-24386b0e/options/. The task stays in backlog.
- 2026-10-18: RFC027 accepted with c: a ticked row keeps its 0.65 dim on every note. ADR-0033 r10 and tickedOpacity's doc comment record the exception; V1 now says so, and the plan, criteria and abstract drop the undimmed row.

## Execution, 2026-10-18 (under the v2.1 lead)

Branch `fix/T108-contrast-of-checked-items-on-colour`, cut from
`89a03e26` (main). The lead runs every status command and commits the
store; none was run here.

### The plan's assumptions, against the tree

```yaml
only these readers paint a muted ink on the fill:  held, with one
  correction. grep over lib/notes/editor for onSurfaceVariant,
  IconButton, PopupMenuButton and Opacity finds the plan's readers,
  ContextRowView, the hints and the bottom bar (B198's). The label
  chips' text is onSurface (the pinned SDK's _ActionChipDefaultsM3),
  so not a reader. "Open the note" is primary, not muted; see Noticed
construction sites:  held. ChecklistRowView, AddListItemRow,
  CheckedSectionHeader, RowHandle only in note_checklist_body.dart
  (RowHandle only in _handle); the other four only in
  note_editor_screen.dart; no test constructs any of them
no IconButtonTheme, IconTheme or PopupMenuTheme colour:  held (grep
  over mobile/lib: none)
PopupMenuButton's colour is enabled-only:  held. It passes
  `color: iconColor ?? popupMenuTheme.iconColor ?? iconTheme.color` to
  an IconButton, which under M3 turns it into styleFrom's
  foregroundColor; ButtonStyleButton.defaultColor resolves the
  disabled state to null, so a greyed menu takes the SDK's default
the dim claim pumps a Default note:  held (no colour in
  note_checklist_body_test.dart)
no other test reads these inks:  held (grep for onSurfaceVariant and
  tickedOpacity under mobile/test: only the broken picture glyph in
  note_editor_colour_test.dart)
```

### The measure, before (Strategy 1)

A throwaway widget test over the real `NoteEditorScreen`,
`AppTheme.light`/`AppTheme.dark`, read each reader's glyph colour and
the product of the `Opacity` widgets above it, on Default, the eleven,
`#0000FF` and `#FFFF00`. Every reader's ink was the same on every fill,
so the ratio over B197's imported grid is that ink composited over each
fill. Worst ratio per reader:

```yaml
                    light: eleven / imported      dark: eleven / imported
ticked words        3.84 Peach / 2.92 #997733     3.15 Fog / 3.12 #003333
ticked box (OSV)    2.50 Peach / 1.88             2.55 Fog / 2.52
onSurfaceVariant    4.46 Peach / 2.72 #261A0D     3.94 Fog / 3.92 #223300
checklist menu      8.51 / 5.44 (black at 87%)    6.71 / 6.67 (white)
Default, every one  clears its bound in both
```

What differs from the paper, without changing a row:

- **The checklist menu does not draw `onSurfaceVariant`.**
  `PopupMenuButton` hands its `IconButton` the ambient
  `IconTheme` colour, which is `ThemeData.iconTheme`: black at 87% in
  light, white in dark. It clears 3:1 everywhere today. V2 still gives
  it `onSurface` on a coloured note (one ink, about 5:1 or more where
  the text claim holds); Default keeps the icon theme's ink.
- `onSurfaceVariant` as text misses 4.5:1 on Peach in light too (4.46),
  not only in dark.
- The ticked box under the dim falls below 3:1 on some imported light
  colours once it draws `onSurface` (2.92 on `#997733`, moved). It is
  the ticked row RFC027 keeps, words and box (ADR-0033 r10), and the
  Goal sets it aside.

### What the plan did not say

- The formatting strip's marks take the `onSurface` foreground only
  while off. With it set on a mark that is on, `styleFrom` would also
  move that mark's press overlay to `onSurface`, and V7 keeps the
  on-state as it is.
- The frames and the measure ran from one throwaway widget test under
  `mobile/test/` (fonts from `$FLUTTER_ROOT`'s `material_fonts`),
  deleted before the gate and never committed.

### Mutations behind the load-bearing tests

Each on `test/notes/editor/note_editor_colour_test.dart`, 41 tests,
reverted after the run.

```yaml
base widgets, new tests in:  +34 -7. Red: every coloured claim in both
  brightnesses (checklist first at box, Clear title, strip) and the
  row in the hand. Default and greyed green
mutation_1 (menu paints Icon(color: onSurface), not iconColor):
  +39 -2. Red: greyed menu, dark and light
mutation_2 (menu iconColor onSurface on Default too):  +39 -2. Red:
  Default checklist, dark and light, at menu
mutation_3 (body does not hand surface to RowHandle):  +38 -3. Red:
  coloured checklist dark and light at handle, and the row in the hand
contrast test, Fog dark set to #3A7A90 in note_palette.dart:  +11 -2.
  The new text claim red with ['Fog at 3.72:1'] (and the swatch
  icon claim at 3.35:1)
after:  colour test +41, contrast test +13, all passed
```

### Noticed, reported to the lead

- "Open the note" is `primary` on the fill: 3.93:1 on Fog in dark,
  3.09:1 on Peach in light, 1.88:1 on an imported colour moved to the
  bound in light. Not a quiet reader; which ink a text button takes on
  a coloured note is a look choice, so not folded in.
- 2026-10-18 lead: review round 1, exit accept, 0 blocking findings, 4 nits; no RFC; the reviewer ran every probe. The lead fixed two nits in agent1 and amended the tip to cf362516: editor.md no longer names who decided the ticked grey and gives the ticked box's ratio beside the words'; the colour test's file doc had a broken line. The two other nits (the text claim over the eleven cannot fail alone; the ticked box falls under 3:1 under the decided dim) stay noted. The same reviewer re-checks the amended diff before the accept.
- 2026-10-18 lead: re-check round 2, exit back, 2 findings in the lead's own edit (a 95-character line; 3.16:1 given the wrong place). Fixed and amended to f27ca811; the same reviewer re-checks.
- 2026-10-18 lead: re-check round 3 at f27ca811, exit accept, 0 findings; the reviewer ran every probe. Accepted by the lead.
