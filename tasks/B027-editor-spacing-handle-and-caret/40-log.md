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
