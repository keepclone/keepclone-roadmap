# Plan

## Analysis

Where each figure lives today, and what actually sets it.

```yaml
body pitch:
  noteEditorStyle:      text style is theme.textTheme.bodyLarge verbatim
  note_editor_style.dart:
    noteBodyLineHeight: noteBodyFontSize(theme) * (bodyLarge.height ?? 1.5)
  reality: Material's englishLike2021 bodyLarge is 16sp x 1.50 -> a 24dp
    line box. B015 made that box exactly one line high at both ends
    (applyHeightToFirstAscent / applyHeightToLastDescent) and zeroed the
    paragraph's block padding, so the box *is* the pitch. Nothing states
    the ratio.

title:
  note_editor_screen.dart _Header (~l.956): TextField with
    InputDecoration(hintText: 'Title', border: none), style headlineSmall
  reality: the decorator's unfilled-borderless M3 default is
    fromSTEB(0, 8, 0, 8) and the container floor is kMinInteractiveDimension
    unless dense/collapsed/expanding (input_decorator.dart:1108), so a
    one-line title is 8 + 32 + 8 = 48dp exactly and the gap under it is 8.
    headlineSmall is 24sp x 1.33 -> a 32dp line box; nothing states it.

gutter:
  note_text_styles.dart: noteCheckboxColumn 26, noteCheckboxGap 4,
    noteCheckboxGlyph 20
  note_drag_handle.dart: width 24, _glyph 20; SizedBox height is lineHeight
  note_checkbox.dart:    width/gap/_glyph alias the three above; SizedBox
    height is lineHeight; Padding(right: gap)
  note_line_gutter.dart: a Row, crossAxisAlignment start, handle then box,
    nothing between them; indentStep = NoteCheckbox.width + gap = 30
  drawn_rows.dart (~l.133): DuplicatedParentLine rebuilds the same geometry
    by hand -- SizedBox(width: NoteDragHandle.width), then the box column
  note_preview_plan.dart:107: a card reads the three through
    noteScaledToBody; NoteCardMetrics measures and caches card heights off
    the plan, so a card follows the plan automatically

caret:
  noteEditorStyle: cursorColor theme.colorScheme.primary, cursorWidth the
    packaged 2.0 (editor_style.dart:20, and desktop() takes it)
  title: nothing -- the TextField takes primary from the theme
```

Two facts that decide the shape of the change:

- **A boxed line's controls are sized to `lineHeight` today**, and
  `lineHeight` is about to become 20dp while the glyphs become 24dp. A
  24dp `Icon` inside a 20dp box paints outside it. The row minimum is
  what makes a 24dp control legal, so it is not an optional extra.
- **`_NoteLine` (the `blockWrapper`) is the only thing that wraps a whole
  row** -- the gutter rides in the block's own `actionTrailingBuilder`, so
  a minimum applied inside the gutter would move the box and not the line.

## Implementation Strategy

State every figure at the place its reader already goes, and let the
existing rescaling carry it to the card.

```yaml
note_editor_style.dart:      the body's pitch and the caret's width
note_text_styles.dart:       what the editor and a card share -- the
                             checkbox column, its gap, its glyph, and the
                             row a boxed line stands in
note_drag_handle.dart:       the handle's column, its glyph and its gap
note_editor_screen.dart:     the title's own spacing, in _Header
app_theme.dart:              the caret's colour role, beside noteCheckbox
                             and noteDragHandle
```

**The figures.** All in dp, all measured off the S23 frame at 3 px = 1 dp.

| | today | stated |
|---|---|---|
| body line box | 24 (theme, 1.5) | 20 (16sp x 1.25) |
| title line box | 32 (theme, 1.33) | 30 (24sp x 1.25) |
| above the title | 8 (decorator) | 45 |
| below the title | 8 (decorator) | 24 |
| handle column | 24 | 24 |
| handle glyph | 20 | 24 (ink 10 x 15.7) |
| handle -> box | 0 | 16 |
| checkbox column | 26 | 24 |
| checkbox glyph | 20 | 24 (ink an 18 square) |
| box -> text | 4 | 12 |
| indent step | 30 | 36 (= column + gap) |
| boxed line row | one line box | at least 48 |
| caret width | 2 | 1 |
| caret colour | `primary` | `onSurface` |

A checklist line's text then starts at 16 + 24 + 16 + 24 + 12 = **92dp**,
against Keep's 94 -- the two dp are this app's 16dp note inset against
Keep's ~18, and the inset is not this task's to move.

**Shapes rejected.**

- *Keep's glyphs on our packed rows, without the row minimum.* An 18dp
  square in a 20dp line box leaves 2dp; a run of ticked lines reads as a
  stack of touching boxes. Keep's box has air because its row is 48dp.
- *Keep's columns and gaps with the 20dp glyphs kept.* Costs no new number
  and matches the columns, but leaves the box visibly smaller than Keep's
  and leaves the row unstated -- which is the number the other two depend
  on.
- *`isDense: true` with an explicit `contentPadding`.* Also drops the
  floor, but leaves the title's spacing as a figure argued against a
  default. `InputDecoration.collapsed` keeps the hint, zeroes the padding
  and hands the whole statement to `_Header`.
- *Keep's own row rule, `max(48, content + 8)` with the box centred in the
  row's first 48dp.* Faithful, but it floats the box away from the first
  line of a wrapped item -- which is worse than what this app already
  documents ("one box per line, aligned to the first of them"). The row
  minimum is taken; the 4dp intrinsic padding and the floating box are not.
- *Following the pitch into the card's `bodyMedium`.* The card's rows are
  measured and cached against the resolved style, so a line-height change
  there is a notes-list change with its own height-prediction
  consequences. The card follows through `noteScaledToBody` and nothing
  else.

**Where the title's space goes.** The padding sits on the `TextField`
inside `_Header`, not on the header's `Column`: every note then shows the
same space above its title whatever precedes it, and a note carrying an
attention or copy strip keeps that strip's own rhythm rather than gaining
45dp above it.

**What has to stay true.** The equality `B015` established is the one
property the pitch change could break: two lines a return separated stand
exactly as far apart as two that wrapped. It survives because the
mechanism is untouched -- the paragraph still carries no block padding and
the height is still applied to the first ascent and the last descent -- and
`note_editor_line_pitch_test.dart` asserts equalities rather than pixel
counts, so it holds without being rewritten.

## Files to Modify

```yaml
frontend/lib/notes/presentation/note_text_styles.dart:
  the three checkbox figures take Keep's values, and the row a boxed line
  stands in joins them -- it is shared, because the card scales it too
frontend/lib/notes/presentation/note_editor/note_editor_style.dart:
  the body's line-height ratio is stated and read by both noteEditorStyle
  and noteBodyLineHeight; the caret's width joins it; cursorColor and
  cursorWidth stop taking the packaged and the accent defaults
frontend/lib/notes/presentation/note_editor/widgets/note_drag_handle.dart:
  the glyph grows to the column, a gap to the box is stated, and the
  control is sized to its glyph rather than to the line
frontend/lib/notes/presentation/note_editor/widgets/note_checkbox.dart:
  the same, through the shared figures
frontend/lib/notes/presentation/note_editor/widgets/note_line_gutter.dart:
  the reserved width for an unmovable line covers the new gap, and
  indentStep follows the column and the gap it is built from
frontend/lib/notes/presentation/note_editor/widgets/drawn_rows.dart:
  DuplicatedParentLine lines up with a real row: the same reserved handle
  column, the same gap, the same row minimum
frontend/lib/notes/presentation/note_editor/note_editor_screen.dart:
  _Header states the space above and below the title, the title's own line
  pitch and its caret, and its decoration stops supplying an interactive
  floor
frontend/lib/core/theme/app_theme.dart:
  the caret's colour role, beside noteCheckbox and noteDragHandle
frontend/lib/notes/presentation/preview/note_preview_plan.dart:
  a card's checklist row takes the shared row minimum through
  noteScaledToBody, so the preview reads at the same proportions
frontend/doc/architecture/editor-screen.md:
  the pitch section names the stated ratio and where it lives; the title
  section gains the floor it drops and why; the checkbox section gains the
  row minimum; a trap for the 48dp interactive floor
frontend/test/notes/*:
  the claims below
```

## Task Checklist

Ordered so that no intermediate state paints a 24dp glyph into a 20dp box.

1. Establish the baseline: `fvm flutter analyze` and `fvm flutter test`
   green before the first edit, and record which of the Definition of done
   greps already return what.
2. State the caret: the colour role in `app_theme.dart`, the width in
   `note_editor_style.dart`, and both applied in `noteEditorStyle` and in
   `_Header`'s `TextField`.
3. State the boxed line's row minimum in `note_text_styles.dart` and apply
   it in `_NoteLine` -- content centred in the row while it is shorter than
   the minimum, and growing with its text past it.
4. Take Keep's gutter figures: the three in `note_text_styles.dart`, the
   handle's glyph and its new gap in `note_drag_handle.dart`, the reserved
   width and `indentStep` in `note_line_gutter.dart`, and the same in
   `drawn_rows.dart`. Size both controls to their glyph rather than to the
   line.
5. State the body's pitch in `note_editor_style.dart` and route both
   `noteEditorStyle` and `noteBodyLineHeight` through it.
6. Carry the row minimum into `note_preview_plan.dart` through
   `noteScaledToBody`.
7. Rework `_Header`: `InputDecoration.collapsed`, the stated title pitch,
   and the stated space above and below.
8. Tests, for the claims listed below.
9. Documentation: `editor-screen.md`, in the same pass.
10. Run the done gate, and compare by hand against the reference
    screenshots in both brightnesses.

**The claims the tests have to settle** — each is a claim, not a recipe;
how to isolate it is the executor's to design.

```yaml
- a one-line title's field is exactly its own line box tall: no 48dp floor
- an empty title still reads its hint
- a title that wraps stands at the stated pitch
- two body lines a return apart stand exactly as far apart as two that
  wrapped                                    # the existing test, unchanged
- a body line box is the stated pitch
- a boxed line stands at the stated row minimum
- a boxed line that wraps past that minimum grows with its text, and its
  box stays beside its first visual line
- a line that may not be moved keeps its box in the column a movable
  line's box stands in
- a nested line's box lands where its parent's words begin
- a drawn parent line's box and words stand in the same columns a real
  line's do
- the caret in the title and the caret in the body are the same colour and
  the same width
- a card's checklist preview reads the shared figures at the card's size
```

## Boundaries

What must not move, and why.

```yaml
B015's mechanism:
  ParagraphBlockComponentConfiguration.padding stays EdgeInsets.zero,
  applyHeightToFirstAscent and applyHeightToLastDescent stay true, and
  EditorStyle.padding stays zero on every edge. They are what makes a
  typed line and a wrapped one equal, and the padding is per block rather
  than around the document -- a vertical figure there is line spacing.

the note's horizontal inset:
  note_editor_screen.dart's Padding(horizontal: 16) is not this task's.
  The 2dp this leaves against Keep is that inset, and moving it would move
  the header, the footer and the drag overlay with it.

selectionColor:
  primary at alpha 0.3 stays. A selection is not a caret, and nothing was
  measured about it.

noteHeadingSizes / noteHeadingStyleFor:
  a heading's size table is not one of these numbers, and
  _checkedLineStyle reads it to keep the strike on an H1 the same painted
  weight as the strike on a sentence.

the card's own text styles:
  note_card_metrics.dart keeps textTheme.bodyMedium and titleMedium as
  they resolve. The card's rows are measured and cached against the
  resolved style; the card follows this task through noteScaledToBody and
  through nothing else.

the strips above the title:
  _AttentionStrip and _CopyStrip keep their own margin: only(top: 8).

Keep's intrinsic item padding, and its floating box:
  the row minimum is the only vertical statement this task makes about a
  boxed line. No ~4dp padding per item, and the box stays beside the first
  visual line of a wrapped one rather than centring in the row's first
  48dp.

what nesting is:
  ChecklistOrder and ChecklistView are untouched. Nesting stays an
  attribute rather than tree depth (ADR-0007); only the step it insets by
  moves.

the wire:
  nothing here reaches content_json. The server never reads note content
  (ADR-0001), and this task adds no field, no migration and no record.
```

## Definition of done

Run from `frontend/`. The baseline for the greps is established in step 1,
before the first edit.

```sh
fvm dart format .                                   # no file reformatted
fvm flutter analyze                                 # no issues
fvm flutter test                                    # all green

# the numbers are stated where the reader looks for them
grep -n "noteBoxedLineMinHeight" lib/notes/presentation/note_text_styles.dart
grep -rn "noteBoxedLineMinHeight" lib/notes/presentation/note_editor/ \
                                  lib/notes/presentation/preview/
grep -n "noteBodyLineHeightRatio" \
  lib/notes/presentation/note_editor/note_editor_style.dart
grep -n "noteCaretWidth" \
  lib/notes/presentation/note_editor/note_editor_style.dart
grep -n "noteCaret" lib/core/theme/app_theme.dart

# and the defaults they replace are gone
grep -n "cursorColor: theme.colorScheme.primary" \
  lib/notes/presentation/note_editor/note_editor_style.dart   # nothing
grep -n "bodyLarge?.height" \
  lib/notes/presentation/note_editor/note_editor_style.dart   # nothing
grep -n "InputDecoration(" \
  lib/notes/presentation/note_editor/note_editor_screen.dart  # nothing
grep -n "InputDecoration.collapsed" \
  lib/notes/presentation/note_editor/note_editor_screen.dart  # one hit

# the gutter's own gap exists and the reserved column covers it
grep -n "gap" lib/notes/presentation/note_editor/widgets/note_drag_handle.dart
grep -n "NoteDragHandle.gap" \
  lib/notes/presentation/note_editor/widgets/note_line_gutter.dart \
  lib/notes/presentation/note_editor/widgets/drawn_rows.dart

# the doc says where each lives
grep -n "noteBoxedLineMinHeight\|noteBodyLineHeightRatio\|collapsed" \
  doc/architecture/editor-screen.md
```

By hand, and not a command: the editor and the notes list compared against
the four reference screenshots, in both brightnesses, with a coloured note
among them.

## Risks

```yaml
- risk: a 24dp glyph lands in a 20dp line box before the row minimum does,
        and the icon paints outside its own control
  shows: the checklist's boxes overlap the lines above and below them
  guard: the checklist orders the row minimum ahead of the glyph change

- risk: the row minimum is applied with a widget that needs a bounded
        height. The note renders in a ScrollablePositionedList, so a
        boxed line's max height is unbounded and a plain Center resolves
        to infinity
  shows: an assertion at layout, or a row that fills the viewport
  guard: the claim is "at least the minimum, content centred while it is
         shorter, growing with its text past it" -- whatever satisfies it
         has to shrink-wrap the child's height first

- risk: the card gets taller everywhere a checklist is previewed
  shows: note_card_test, note_card_metrics_test, masonry_layout_test or
         note_preview_test carrying expectations tied to the old figures
  guard: they are in the suite, and the suite is the gate

- risk: InputDecoration.collapsed drops something else the field was
        getting from the decoration -- the hint's semantics, or the
        read-only note's behaviour
  shows: an empty title that announces nothing, or a hint that no longer
         takes the field's own size and weight
  guard: the hint is one of the claims the tests settle

- risk: golden_path_check.py's body_tap_point picks a point in the note's
        first line from the view hierarchy, and the first line moved
  shows: the check taps into no block and leaves the caret nowhere
  guard: it is a by-hand check against a running stack on a connected
         device, not part of the gate; run it if a device is available and
         say so either way

- risk: the two dp between this app's 92 and Keep's 94 read as a mismatch
        at review
  shows: a reviewer measuring the screenshot and finding 92
  guard: it is the note's own 16dp inset against Keep's ~18, named in the
         description and out of this task's boundaries
```
