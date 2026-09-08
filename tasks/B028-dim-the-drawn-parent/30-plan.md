# Plan

## Analysis

Where the dim lives today, and where the copy stands relative to it.

```yaml
the ticked row's dim:
  note_editor_style.dart _NoteLine._rowsAround (~l.471-491):
    Column [ header, drawnParent, Padding(Opacity(ticked ? 0.65 : 1, block)) ]
  reality: the Opacity is the third slot's. The copy is the second slot,
    _inARow(DuplicatedParentLine(parent: drawnParent)), and stands outside
    it at 1.0.

the lifted row's dim:
  reordering_line.dart _underTheFinger (~l.262-269): the same constant,
    applied by the overlay because the wrapper's Opacity does not hang
    under a line in the air. The copy has no handle and is never lifted,
    so this path never sees it.

the constant:
  app_theme.dart checkedLineOpacity = 0.65 (~l.143-155): "what is done is
    the item and not the sentence" is why it is over the row; "a ticked
    item is still content" is why it is 0.65 and not Material's half.
  noteCheckbox (~l.157-163): onSurfaceVariant, "not dimmed a second time
    for a ticked line" — the box relies on the row's dim.

the copy:
  drawn_rows.dart DuplicatedParentLine.build (~l.122-162):
    InertToTheEditor > IgnorePointer > Semantics(label) > Row [
      SizedBox(handle column + gap),
      Padding(SizedBox(Icon check_box_outline_blank, noteCheckbox colour)),
      Expanded(Text(parent words, editorStyle.textStyleConfiguration.text))
    ]
  words: onSurface, through the editor's own style (note_editor_style.dart
    ~l.93). box: onSurfaceVariant. Nothing in the chain is an Opacity.

what already measures it:
  note_checkbox_test.dart dimOver (~l.109-113): every Opacity above a
    finder multiplied together — placement-agnostic.
  'and a drawn parent stands in a real line's columns' (~l.344-368): finds
    the copy's box by icon and its words by text, under find.byType(
    DuplicatedParentLine). The same two finders serve the new claim.
  'its text is struck and the whole row is dimmed' (~l.372-393): holds
    checkedLineOpacity over a ticked box and 1 over an unticked one.
```

Two facts that decide the shape:

- **The copy is never a state of a line; it is a kind of row.** A ticked
  row's dim is `ticked ? x : 1.0` in the wrapper because the same block is
  sometimes dimmed and sometimes not. The copy is always a reference, so
  its dim is part of what the widget is, not something applied to it from
  outside.
- **No opacity below 0.6 clears 4.5:1 in light, and none below 0.5 clears
  3:1** (`10-description.md`, Evidence). The decision on record is 0.38
  with no floor, so the constant carries an exemption, not a measurement
  against a bar — and it carries it alone, because the copy is drawn by
  the editor and by nothing else.

## Implementation Strategy

One constant, one `Opacity`, one test, and the whole of the reasoning on
the constant — in the one file that draws the copy.

```yaml
drawn_rows.dart:     static const opacity = 0.38 on DuplicatedParentLine,
                     the way NoteDragHandle.width and NoteCheckbox.gap are
                     that widget's figures. Its doc comment carries the
                     Decision block of 10-description.md in prose: why a
                     figure of its own rather than checkedLineOpacity, why
                     0.38, why no contrast floor (the copy is the second
                     rendering of words at full strength one section up,
                     and answers nothing), that a dark coloured note takes
                     it near 2:1 by design, and that it is here and not in
                     AppTheme because nothing but this widget draws it.
                     build wraps the Row in Opacity(opacity: opacity),
                     inside the Semantics so the label stays outermost.
note_checkbox_test:  the claims below, beside the geometry test
```

**Shapes rejected.**

- *Reuse `checkedLineOpacity`.* One constant, and the copy would sit level
  with the ticked rows, told apart only by not being struck. Rejected by
  the maintainer: Keep's copy is fainter than either neighbour, and level
  is not fainter.
- *A value that clears 3:1 (0.5).* Defensible as "a non-text component's
  floor", and a step below 0.65. Rejected by the maintainer in favour of
  Material's disabled strength; the row is exempt, not held to a lower bar.
- *Apply the dim in `_rowsAround`, like the ticked row's.* Works, and
  `dimOver` would measure it the same. Rejected because the wrapper's
  `Opacity` expresses a state (`ticked`) and the copy has none; putting it
  in the widget keeps "what a copy looks like" in the file that says what
  a copy is.
- *Dim through the text colour and the icon colour.* Two figures to keep in
  step, and `checkedLineOpacity`'s own comment already says why the dim is
  one `Opacity` over the row: the box and the words step back together.
- *A row in `control_chrome_contrast_test.dart`.* There is no floor to
  hold, so a contrast assertion would either be false or assert nothing.
  The ordering claim (copy below ticked row) is the widget test's.
- *`AppTheme.drawnParentOpacity` beside `checkedLineOpacity`, with the
  exemption named in `editor-screen.md` and in `frontend/CLAUDE.md`'s
  contrast rule.* The first draft of this plan. Rejected by the
  maintainer: the copy is rendered by the note editor and nowhere else, so
  the figure is one widget's and does not belong in the theme or in a
  cross-cutting rule. The reasoning goes where the figure is, once.

## Files to Modify

```yaml
frontend/lib/notes/presentation/note_editor/widgets/drawn_rows.dart:
  DuplicatedParentLine.opacity with its doc comment, and the Opacity in
  build
frontend/test/notes/note_checkbox_test.dart:
  the claims below
```

Two files. Nothing else changes, and the Boundaries say why.

## Task Checklist

1. Establish the baseline: `cd frontend && fvm flutter analyze` and
   `fvm flutter test` green before the first edit, and record which
   Definition of done greps already return what.
2. `cairn context` on `drawn_rows.dart`.
3. Add `static const opacity = 0.38` to `DuplicatedParentLine` with the
   doc comment described above — it is the only place the reasoning goes.
4. Wrap the copy's `Row` in `Opacity(opacity: opacity)` inside
   `DuplicatedParentLine.build`, inside the `Semantics`.
5. Tests for the claims below, in `note_checkbox_test.dart` next to the
   geometry test that already finds the copy's box and words.
6. Run the done gate, and look at a nested-and-ticked list once in each
   brightness on a plain note and on a Fog note.

**The claims the tests have to settle** — each is a claim, not a recipe;
how to isolate it is the executor's to design.

```yaml
- the copy's box and the copy's words both read at
  DuplicatedParentLine.opacity
- the copy is dimmer than the ticked line under it, which still reads at
  checkedLineOpacity
- the live parent above the section reads at 1
- DuplicatedParentLine.opacity is below checkedLineOpacity  # the relation,
                                  # so a later retune cannot silently
                                  # invert it
- the copy still answers no tap        # the existing test, unchanged
- the copy still stands in a real line's columns  # existing, unchanged
```

## Boundaries

What must not move, and why.

```yaml
app_theme.dart:
  untouched. checkedLineOpacity stays 0.65 with its comment as it is, and
  no drawnParentOpacity joins it: the copy is drawn by the editor and by
  nothing else, so its figure is the widget's, not the theme's. That is the
  maintainer's call on record, not an oversight to correct.

editor-screen.md and frontend/CLAUDE.md:
  untouched. The contrast exemption is documented on the constant and
  nowhere else — a small local thing stays small and local. Do not add a
  clause to the 4.5:1 rule, a paragraph to the drawn-section doc, or a
  trap.

the ticked row's Opacity in _rowsAround:
  untouched, including the `ticked ? x : 1.0` shape. The copy's dim goes
  in the copy, not in the wrapper.

reordering_line.dart:
  untouched. The copy has no handle and is never lifted; a dim there would
  be dead code.

the copy's geometry, gesture arena and semantics:
  the handle column, the gap, the box column, InertToTheEditor,
  IgnorePointer and the "Parent of the item below" label all stay exactly
  as they are. B027's geometry test and the tap test hold them.

the copy is not struck:
  it copies an unticked line's words and takes no decoration. Dim is the
  only thing that changes about how it looks.

noteCheckbox and noteDragHandle roles:
  onSurfaceVariant stays. The box is dimmed through the row, never through
  its colour.

coloured-note contrast:
  a ticked row on Peach or Fog already sits under 4.5:1. That is a finding
  of its own, not this task's; do not retune anything to fix it.

control_chrome_contrast_test.dart:
  no new pair. The row has no floor to hold.

the wire and the document:
  nothing here reaches content_json or the node (ADR-0001, ADR-0007). No
  field, no attribute, no migration.
```

## Definition of done

Run from the repository root unless a line says otherwise. The baseline for
the greps is established in checklist step 1, before the first edit.

```sh
cd frontend && fvm dart format .        # no file reformatted
cd frontend && fvm flutter analyze      # no issues
cd frontend && fvm flutter test         # all green

# the constant exists once, is applied once, and is held by a test
grep -c "static const opacity = 0.38" \
  frontend/lib/notes/presentation/note_editor/widgets/drawn_rows.dart           # 1
grep -c "Opacity(" \
  frontend/lib/notes/presentation/note_editor/widgets/drawn_rows.dart           # 1
grep -n "DuplicatedParentLine.opacity" frontend/test/notes/note_checkbox_test.dart   # at least one assertion

# it stayed local: only two files change, and the theme, the docs and the
# other two dim sites are as they were
git diff --name-only -- frontend/ | grep -v \
  "widgets/drawn_rows.dart\|test/notes/note_checkbox_test.dart"                  # nothing
grep -rn "drawnParentOpacity" frontend/                                         # nothing
grep -c "checkedLineOpacity = 0.65" frontend/lib/core/theme/app_theme.dart      # 1
```

By hand, and not a command: a note with an unticked parent and a ticked
child, in both brightnesses, on a plain note and on a Fog note — the copy
is visibly the faintest of the three rows, and still legible as a word.

## Risks

```yaml
- risk: the Opacity lands outside IgnorePointer or Semantics and the tap
        or the label test changes behaviour
  shows: 'a tap on either drawn row misses the line below' or the
         semantics label check failing
  guard: the Opacity goes inside the Semantics, around the Row; the
         existing tests are in the gate

- risk: 0.38 over a dark coloured note reads as missing rather than faint
  shows: the by-hand check on a Fog note in dark, where the words sit
         near 2:1
  guard: accepted on record (10-description.md, Decision); the constant's
         comment says so, so a reviewer finds a decision and not an
         oversight

- risk: a reader of frontend/CLAUDE.md's contrast rule "fixes" the copy
        back to 4.5:1 in a later pass, since the rule itself names no
        exemption
  shows: the widget test holding the relation fails the moment the copy is
         no longer below the ticked row
  guard: the reason sits on the constant they would have to edit, and the
         relation is asserted, not only the value; keeping the rule
         untouched is the maintainer's decision on record

- risk: the widget test asserts the constant's value rather than the
        relation, so a later retune of either number passes while the
        copy is no longer below the ticked row
  shows: nothing, which is the problem
  guard: the relation is one of the claims; assert it, not only the value
```
