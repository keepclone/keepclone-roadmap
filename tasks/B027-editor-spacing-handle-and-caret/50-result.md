# Result

## Commit

```
fix(editor): state every figure a note is laid out with, against Keep

Each of them was a default of whatever drew it: Material's 1.50 line
height for the body, the 8dp an InputDecoration pads a field with and
the 48dp it floors one at for the title, AppFlowy's 2dp accent-coloured
caret, and a gutter whose two controls stood flush against each other.
Keep's own figures were measured off a Galaxy S23 frame at 3px = 1dp
and are now written down where the reader looks for each: the shared
checkbox figures and the row a boxed line stands in in
note_text_styles.dart, the body's pitch and the caret's width in
note_editor_style.dart, its colour beside the other note roles in
AppTheme, the handle's column and gap in note_drag_handle.dart, the
title's own spacing in _Header.

The row minimum is what pays for Keep's 24dp glyphs: an 18dp square in
a 20dp line box needs the 48dp item around it, or a run of ticked lines
reads as a stack of touching boxes. It goes on the block wrapper, which
is the only hook that reaches a whole row. A card does not take it —
Keep stands a card's items 21.33dp apart where it gives them 48 in the
note — so a preview floors a row at its own box instead.

B015's equality is untouched: the paragraph still carries no padding,
the height still applies to the first ascent and the last descent, and
a wrapped line still stands exactly as far from its neighbour as a
typed one.

Closes B027
```

## Summary

Every number the editor lays a note out with is now stated, with the
measurement it came from beside it, and each was checked on a device against
Keep's own frames. Three of them move the note visibly: the body's line box
(24 → 20), the space around the title (8/8 → 45/24, and no 48dp interactive
floor under it), and the gutter, where Keep's 24dp glyphs and 16/12dp gaps
put a checklist line's first letter at 92dp against Keep's 94.7. The caret is
a neutral 1dp bar in both text stacks instead of a 2dp amber one in the body
and whatever the theme handed the title.

Two things are worth a reviewer's attention before the diff:

- **The pitch is `TextStyleConfiguration.lineHeight`, not a `height` on the
  text style.** `AppFlowyRichText` rebuilds every run as
  `text.copyWith(height: textStyleConfiguration.lineHeight)`, so a height set
  on the style is accepted, reads back as set, and never reaches the screen.
  It is a trap on `note_editor_style.dart` now.
- **The card does not take the row minimum**, and the plan said it should.
  The by-hand pass is what caught it: on the notes list a checklist item
  stood 42dp tall against 20dp for the same words as plain text. Keep's own
  list, measured, stands them 21.33dp apart — so a preview row floors at its
  own box, which lands 21dp at `bodyMedium`. Plan step 6 is reversed and the
  reason is written down.

## Changes

```yaml
lib/notes/presentation/note_text_styles.dart:
  the three checkbox figures take Keep's (column 26 -> 24, gap 4 -> 12,
  glyph 20 -> 24) and noteBoxedLineMinHeight joins them at 48

lib/notes/presentation/note_editor/note_editor_style.dart:
  noteBodyLineHeightRatio (1.25) and noteCaretWidth (1.0) are stated;
  noteEditorStyle sets the pitch as the configuration's lineHeight and takes
  the caret's colour from AppTheme.noteCaret; noteBodyLineHeight reads the
  ratio instead of the theme; noteLineWrapper puts every boxed line -- and
  the copy drawn above a sunk child -- in a row of at least the minimum,
  content centred while it is shorter and growing with its text past it

lib/core/theme/app_theme.dart:
  AppTheme.noteCaret, beside noteCheckbox and noteDragHandle

lib/notes/presentation/note_editor/widgets/note_drag_handle.dart:
  the glyph grows to its 24dp column, the 16dp gap to the box is stated and
  sits outside the recognizer, and the control is sized to its glyph

lib/notes/presentation/note_editor/widgets/note_checkbox.dart:
  the same, through the shared figures

lib/notes/presentation/note_editor/widgets/note_line_gutter.dart:
  a line that may not be moved reserves the handle's column and its gap;
  indentStep follows the box's column and gap to 36

lib/notes/presentation/note_editor/widgets/drawn_rows.dart:
  the drawn parent takes the same reserved column and gap, sizes its box to
  its glyph, and draws its words with the style the editor lays real lines
  out in rather than with the theme's bodyLarge

lib/notes/presentation/note_editor/note_editor_screen.dart:
  _Header states the space above and below the title and the title's own
  pitch, gives it the shared caret, and drops the decoration's interactive
  floor with InputDecoration.collapsed

lib/notes/presentation/preview/note_preview_plan.dart:
  a card's checklist row keeps flooring at its own box, and now says why it
  is the one checklist figure that does not follow the editor

doc/architecture/editor-screen.md:
  the stated pitch and where it lives; the caret; the title's spacing and the
  floor it drops; the row a boxed line stands in, the gutter's columns, and
  the row being the one figure a card does not take. Two new traps: the
  overwritten text-style height, and the 48dp InputDecoration floor
```

## Tests

```
fvm dart format .     0 of 308 files changed
fvm flutter analyze   No issues found
fvm flutter test      1838 passed (1825 at the baseline)
```

Thirteen tests added, one deleted and two rewritten (the log says why):

```yaml
note_editor_style_test.dart:
  the caret is a neutral bar and the selection keeps the accent
  a body line box is the pitch this app states, not the theme's
note_editor_line_pitch_test.dart:
  and a line is laid out at the pitch this app states
  (deleted: and a note showing its checkboxes keeps that pitch)
note_checkbox_test.dart:
  the box leaves the words at the pitch they were laid out at (rewritten)
  a boxed line stands in a row of the stated minimum
  and one that wraps past it grows with its text
  the handle, the box and the words take Keep's columns
  a line that may not be moved keeps its box in the column
  a nested line's box lands where its parent's words begin
  and a drawn parent stands in a real line's columns
note_editor_screen_test.dart:
  a one-line title is exactly its own line box tall
  an empty title still reads its hint
  a title that wraps stands at the note's own pitch
  the title and the body show one caret, not two
note_preview_view_test.dart:
  stands its items at Keep's card pitch, not the note's row
  and the height it was packed at is the height it draws
```

**On a device** — an emulator at 1080x2400, density 480, so 3px = 1dp, the
scale the reference frames were measured at, against the stack on `:8080`:

```
tool/golden_path_check.py                      ALL CHECKS PASSED
```

And the by-hand comparison, measured off the device's own semantics bounds
rather than off ink, beside Keep's four frames measured the same way:

| | Keep | this app |
|---|---|---|
| body line box | 60px (20.00dp) | 60px (20.00dp) |
| title line box | 91px (30.33dp) | 90px (30.00dp) |
| above / below the title | ~45 / ~24dp | 135px / 72px (45 / 24dp) |
| checkbox ink square | 54px (18.00dp) | 54px (18.00dp) |
| a boxed line's row | 144px (48dp) | 144px (48dp) |
| text origin | 284px (94.67dp) | 280px (93.33dp) |
| caret | ~2px, `#656565` on `#000` text | 3px (1.00dp), the text's own colour |
| a card's checklist row | 64px (21.33dp) | 63px (21.00dp) |

Both brightnesses, on a coloured note (Coral): the caret is `#1F1B13` on
`#FAAFA8` in light and `#EBE1D4` on `#77172E` in dark — the note's own text
colour in each, and the same in the title as in the body.

The 1.3dp at the text origin is this app's 16dp note inset against Keep's
~18, which the task named and put out of its own boundaries.

## Documentation

`frontend/doc/architecture/editor-screen.md` in the same pass, as above. The
two new traps bind `note_editor_style.dart` and `note_editor_screen.dart`
and come back from `cairn context` on either; `cairn arch check` reports no
findings.

Deliberately left alone: `notes-list.md` names none of these figures — the
card reads them through `noteScaledToBody`, which that page already
describes — and `doc/toolbox.md` gains no row, since this task added no
command.

## Follow-up

- **The selection handle is still `colorScheme.primary`** under a caret that
  is now neutral, so the amber teardrop under a tapped caret is the only
  accent left on a note's text. Before this task both were amber and at
  least agreed. Nothing about selection was measured and the boundaries keep
  it out of this task; it wants a frame of its own to be measured against.
- **A card's checkbox is bigger than Keep's.** Keep draws an 11dp ink square
  on a card against its 18dp in the note; this app scales the note's through
  `noteScaledToBody` and lands at 15.75dp. The relation is what the
  boundaries pin the card to, so a card-specific glyph would be a fourth
  figure — worth measuring before it is worth stating.
- **The checked section's header still stands in the old columns**: its
  chevron sits in `NoteDragHandle.width` and its words begin at 24dp while
  every line below them begins at 92. It was misaligned before this task too
  (24 against 70) and nothing here measured it, so it was left where it was.
- **The note's own 16dp inset** is what leaves this app at 92dp against
  Keep's 94.7. Out of this task's boundaries, and moving it would move the
  header, the footer and the drag overlay with it.
