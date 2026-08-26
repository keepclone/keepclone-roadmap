# Log

## Baseline, before the first edit

```
fvm flutter analyze   -> No issues found
fvm flutter test      -> 1825 passed
```

The done gate's greps, at the baseline: every name the task introduces
returned nothing (`noteBoxedLineMinHeight`, `noteBodyLineHeightRatio`,
`noteCaretWidth`, `noteCaret`, `NoteDragHandle.gap`, and `gap` in
`note_drag_handle.dart`), and every default it replaces returned its one
hit (`cursorColor: theme.colorScheme.primary`, `bodyLarge?.height`,
`InputDecoration(`). Two lines of the gate need reading rather than
counting:

- `grep "noteBoxedLineMinHeight|noteBodyLineHeightRatio|collapsed"` over
  `editor-screen.md` already returned two hits at the baseline, both on the
  word *collapsed* used about the checked section (l.485, l.1180). The
  after-state is those two plus the new ones.
- `grep "gap" note_drag_handle.dart` is a bare word and would match prose;
  it returns the constant and its two uses.

## The plan's one wrong fact: the packaged pitch is not settable where the
## plan says it is

`noteEditorStyle` handing a `TextStyle` with `height: 1.25` to
`TextStyleConfiguration.text` changes nothing on screen.
`AppFlowyRichText` rebuilds every run as
`text.copyWith(height: textStyleConfiguration.lineHeight)` — in
`getTextSpan`, `getPlaceholderTextSpan` and `adjustTextSpan` — so the style
is accepted, reads back exactly as set, and the note goes on rendering at
the packaged 1.5. It cost a probe test to find: the first pass had every
figure right and the note still 24dp per line.

The pitch is `TextStyleConfiguration.lineHeight`, and the test that asserts
it has to assert it there. Written up as a trap on `note_editor_style.dart`.

Also: the plan's evidence cites `appflowy_editor-4.0.0` for
`EditorStyle.cursorWidth`. The pinned version is 6.2.0; the fact holds
there (default 2.0, and `desktop()` takes it).

## Two existing claims the row minimum overturns

Both were assertions that a box never changes a line's height, which is the
sentence this task replaces with a figure.

- `note_checkbox_test.dart`, *a boxed line is exactly as tall as an unboxed
  one*. It became false the moment the glyph (24) grew past the body's line
  box (20): the gutter is now the taller of the two, so a boxed *block*
  measures 24 where an unboxed one measures 20. Invisible in the app — both
  centre in a 48dp row — but real in a test that measures the block. What
  is still true and still worth guarding is that the control never reaches
  the *words*, so the test now measures the line's own rich text against
  `noteBodyLineHeight`.
- `note_editor_line_pitch_test.dart`, *and a note showing its checkboxes
  keeps that pitch*. Same cause. That file installs no `blockWrapper`, so
  its checkbox case measured a configuration the screen never renders — a
  gutter without the row that pays for it. Deleted, and the file now says
  where a checklist's rhythm is measured instead (`note_checkbox_test.dart`,
  which does install the wrapper). Its place is taken by the one figure the
  file was missing: that a line is laid out at the pitch this app states.

The plan predicted this file would hold unchanged. Its three body cases do,
untouched, and they are the ones carrying `B015`'s equality.

## Where the row minimum went, and why not where the plan put it

`_NoteLine` applies it to the drawn parent as well as to the line, rather
than `DuplicatedParentLine` applying it to itself. One statement — every row
of a checklist stands in the same row — instead of the same four lines in
two files, and the drawn copy is already the file that rebuilds a real row's
geometry by hand.

`DuplicatedParentLine` also stopped taking `lineHeight` and now draws its
words with `editorState.editorStyle.textStyleConfiguration.text`: the style
the real lines are drawn with, read off the editor rather than restated. It
was taking `theme.textTheme.bodyLarge`, which is Material's document pitch
and now differs from the note's.

## What the checkbox change did to `lineHeight`, and to `noteBodyLineHeight`

Sizing both controls to their glyph made `lineHeight` dead in
`NoteDragHandle`, `NoteCheckbox`, `NoteLineGutter`, `_boxed`,
`noteLineWrapper` and `_NoteLine`; all six lost it. `noteBodyLineHeight`
therefore has no caller left in `lib/`. It stays — the plan names it as one
of the two readers of the ratio, and it is the module's public answer to
"how tall is a body line", which is what the geometry tests measure against
rather than restating 20. Its doc now says so, so the next reader does not
go looking for a call site.

## Outside the plan's file list: `note_preview_view.dart`

The plan puts the row minimum into `note_preview_plan.dart` and stops there.
`NoteCardMetrics` sums the plan's row heights to predict a card before it
exists and `NotePreviewView` draws those rows, and `ADR-0031` is about those
two not disagreeing — a plan counting 42dp against a widget drawing 21 would
leave every checklist card packed against a gap nothing on screen occupies.
The view takes the same minimum, from the same field, and a test asserts the
drawn height equals the planned one.

## Not done

The by-hand comparison against the four reference screenshots, in both
brightnesses, with a coloured note: this session has neither the screenshots
nor a device. `tool/golden_path_check.py` was not run for the same reason.
Both are named in the result as outstanding.

## The by-hand pass, on an emulator (2026-08-26)

Both checks the first pass could not run were run: a Pixel-class emulator at
1080x2400, density 480 — **3px = 1dp, the same scale the reference frames
were measured at** — against the machine-wide stack on `:8080`.

`tool/golden_path_check.py`: **ALL CHECKS PASSED**. The plan's risk about
`body_tap_point` picking a point in a line that had moved did not
materialise.

Measured off the device's own semantics bounds rather than off ink, so the
figures are the widgets' and not a guess at where a glyph starts:

```
title field       [48,304][1032,781]   = 45dp + 3 x 30dp + 24dp  = 159dp
a boxed line      [48,781][1032,925]   = 48dp exactly, and the next at 925
handle            [48,817][168,889]    = 40dp wide (24 + 16), 24dp tall
checkbox          [168,817][276,1033]  = 36dp wide (24 + 12), 24dp tall
                                          both centred in the 48dp row
text origin       276px                = 92dp
caret             3px = 1.00dp, one line box tall, #1F1B13 light /
                  #EBE1D4 dark, the same in the title and in the body
```

Against Keep's own frames, measured the same way: body pitch 60px in both;
title pitch 91px there against 90 here; the checkbox's ink square **18.00dp
in both**; row 144px in both; text origin 94.67dp there against 93.33 here
— the 1.3dp is this app's 16dp inset against Keep's ~18, which is where the
task said it would be.

## What the by-hand pass overturned: the card does not take the row

The one figure the plan inferred rather than measured. On the notes list, a
checklist item stood 42dp tall against 20dp for the same words as plain
text — the same note, twice, side by side on the list. There was no Keep
reference for a card in the task's evidence, so the maintainer produced one:
Keep's own list stands a card's checklist items **64px = 21.33dp** apart,
flat across nine consecutive items, where it gives them 48dp in the note.

So the card floors a preview row at its own box, `math.max(boxGlyph, text)`
— 21dp at `bodyMedium`, a third of a dp off Keep's measured pitch — and
`noteBoxedLineMinHeight` stops being scaled to it. Plan step 6 is reversed,
and `note_preview_view.dart` loses the minimum it had grown with it. The
argument is now written down where the next reader will look: the row exists
to make a control pressable, and `F050` took the controls off a card.

The Definition of done's `grep -rn "noteBoxedLineMinHeight"` over the two
directories therefore returns `note_editor/` only, plus the sentence in
`note_preview_plan.dart` that says why the card does *not* take it.

## Also found, and not fixed

The caret is neutral in both text stacks; the **selection handle** that
drops under it on a tap is still `colorScheme.primary`. Before this task
both were amber, so the pair was at least consistent. Nothing about
selection was measured and the boundaries keep it out; the maintainer chose
a follow-up over spending an unmeasured figure here.
