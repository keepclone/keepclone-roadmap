# Keep the strikethrough on an underlined word or a heading in a ticked item

# Abstract

In a ticked checklist item, an underlined word or a heading line is
drawn without the strikethrough the rest of the item has, so the item
reads as only partly ticked: in "buy milk and eggs" with "eggs"
underlined, every word is struck but "eggs". The underline drawn under a
word the keyboard is still composing misses the strike there as well.
Nothing in the note is lost; only how it looks is wrong.

# Context

Found in `B042`'s preparation, 2026-09-27, while working out how the
composing underline must be added to a span (its plan: `merge(...
underline)` "replaces lineThrough on a checked row"). The same
replacement already happens for a word the note itself underlines.

```yaml
at ff4cfbc8:
  mobile/lib/notes/editor/widgets/checklist_row.dart:207-210
    the row's base style: bodyLarge, decoration lineThrough when checked
  mobile/lib/notes/editor/note_body_controller.dart
    buildTextSpan (97-124): each run's span style is
      styleForRun(context, style, run), style being the row's base
    styleForRun (136-150):
      (base ?? TextStyle()).merge(heading).copyWith(
        ...,
        decoration: run.underline ? TextDecoration.underline : null)
copyWith's rule: a null argument keeps the base's value, so a plain
  run keeps lineThrough; an underlined run gets underline alone
```

So in a ticked item "buy **milk** and _eggs_" with *eggs* underlined,
every word is struck through but *eggs*. Nothing is lost from the note;
the item reads as partly ticked.

`B042` (done) added the composing underline in `buildTextSpan`, after
`styleForRun`, with `TextDecoration.combine`, and left `styleForRun`
alone. This task is the same fix one layer down, in `styleForRun`.

Decided, 2026-10-13 (preparation under a lead, open to veto in the
plan):

- **The markup strip does not read `styleForRun`.** It asks the core
  which marks are on (`Command.marksOn`, `editor.md`, "The markup
  strip's marks are the core's answer"), and the title field paints
  `headlineSmall` itself. `styleForRun` has one caller, the
  controller's `_runSpans`. So a combined decoration changes no
  control; the criterion about the strip is dropped, and the doc
  comment on `styleForRun` that names the strip and the title as its
  readers is corrected with the fix.
- **The look follows Keep: the whole ticked item is struck, and its
  formatting is kept.** Keep strikes and greys a ticked item's whole
  text. Its editor is Android's own text, where a strikethrough and an
  underline are separate spans and both are drawn on the same
  characters. Whether Keep lets a list item carry an underline or a
  heading was not checked on a device; this app does (the strip acts
  on a checklist row, `F114` V11), so the strike has to cover them.

## Widened, 2026-09-27

`B042`'s review (its `50-result.md`, Findings to file) found the same
replacement one step earlier in `styleForRun`, for a heading:

```yaml
at 5bd312a6:
  mobile/lib/notes/editor/note_body_controller.dart:201-215
    styleForRun: (base ?? TextStyle()).merge(heading).copyWith(...)
    heading: textTheme.headlineSmall (one) or titleMedium (two)
    the theme's text styles carry decoration TextDecoration.none, and
      merge takes the argument's non-null decoration: a heading run
      loses the ticked row's lineThrough before copyWith runs
  the controller's own doc on _underlined (146-149) says so: "A
    heading run and an underline-marked run carry none of the base's
    decoration"; mobile/doc/architecture/editor.md:330 the same
```

So a heading line in a ticked item is drawn unstruck, as an
underlined word is, and the composing underline `B042` added is drawn
over no strike on either. The fix is one: a run's decoration is the
base's combined with its own, and a heading brings no decoration of
its own. The two doc sentences change with it.

`B042`'s execution also noted (its `40-log.md`, the mutation table,
and Findings to file) that no widget test composes a region ending
before the text's end: an off-by-one at the region's end in the paint
is caught by the unit tests alone, because every widget test composes
up to the end, where the clamp hides it. Not a defect; the widget
test this task adds for a ticked row is the cheap place to close it.

# Goal

Every word in a ticked item is struck through, whatever marks it
carries, a heading line included.

# Acceptance Criteria

- A run in a ticked item carries both the row's `lineThrough` and its
  own underline (`TextDecoration.combine`); an unticked item's
  underlined run carries the underline alone, as now.
- A run with a heading in a ticked item carries the row's
  `lineThrough`; the heading's size and weight are unchanged.
- A ticked item's characters are all drawn struck through while the
  keyboard composes a word in it, an underlined word or a heading
  line included, and the composing underline stops at the region's
  end when the region ends before the item's text does.
- The doc comments on `_underlined` and `styleForRun` and
  `editor.md`'s composing trap say what is true after the change: a
  run keeps the base's decoration, whatever marks or heading it
  carries.

# Evidence

- `B042`'s `30-plan.md`, the rejected `merge` and the Risk "the
  combined decoration drops the checked row's lineThrough anyway",
  2026-09-27
- `mobile/lib/notes/editor/note_body_controller.dart:136-150`,
  `mobile/lib/notes/editor/widgets/checklist_row.dart:207-210`, at
  ff4cfbc8
- `B042`'s `50-result.md` (Findings to file: the heading; the region
  end) and `40-log.md` (the mutation "region end +1"), 2026-09-27;
  `note_body_controller.dart:146-149` and `:201-215`,
  `mobile/doc/architecture/editor.md:330`, at 5bd312a6
- `styleForRun`'s only caller is `_runSpans` (`grep -rn styleForRun
  mobile/lib`); the strip's marks come from `OpenNoteEditor.markIsOn`
  over `Command.marksOn`; the pinned Flutter's `typography.dart` gives
  every theme text style `decoration: TextDecoration.none`; at
  fee46e69, 2026-10-13
