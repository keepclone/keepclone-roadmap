# Keep the strikethrough on an underlined word in a ticked item

# Abstract

An underlined word in a ticked checklist item loses its strikethrough:
the run's underline replaces the row's `lineThrough` rather than being
drawn with it.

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

`B042` (ready) adds the composing underline in `buildTextSpan`, after
`styleForRun`, with `TextDecoration.combine`, and leaves `styleForRun`
untouched on purpose (the markup toolbar and the title field read its
result). This task is the same fix one layer down; whichever of the two
lands second reads the other's shape.

## Open questions

- The markup toolbar reads `styleForRun`'s result to show whether
  underline is on under the caret. With a combined decoration it has to
  ask "contains underline", not "is underline"; preparation reads the
  toolbar's check.
- How Keep draws a formatted word in a ticked item was not checked.

# Goal

Every word in a ticked item is struck through, whatever marks it
carries.

# Acceptance Criteria

- A run in a ticked item carries both the row's `lineThrough` and its
  own underline (`TextDecoration.combine`); an unticked item's
  underlined run carries the underline alone, as now.
- The markup toolbar still shows underline as on for an underlined
  word in a ticked item, and off for a plain one.
- A widget test for a ticked item with an underlined run, asserting
  both decorations on that span.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `B042`'s `30-plan.md`, the rejected `merge` and the Risk "the
  combined decoration drops the checked row's lineThrough anyway",
  2026-09-27
- `mobile/lib/notes/editor/note_body_controller.dart:136-150`,
  `mobile/lib/notes/editor/widgets/checklist_row.dart:207-210`, at
  ff4cfbc8
