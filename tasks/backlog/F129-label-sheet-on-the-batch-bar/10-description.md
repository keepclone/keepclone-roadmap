# Offer the label sheet from the batch bar

# Abstract

The label sheet over a selection is built and tested but the batch bar
offers no label control, because nothing filled its coverage; once the
core answers label ids, wire it.

# Context

On the notes list, with notes selected, the batch bar has pin, colour,
archive and trash — and no label action. Keep's bar has one: it opens
a sheet listing every label, ticked where all selected notes carry it,
marked where some do, and a tap adds the label to all of them or
takes it off all of them. The old client had the same sheet.

```yaml
mobile/lib/notes/list/widgets/label_sheet.dart
  tri-state by label id over the untrashed labels, with its own test
mobile/lib/notes/list/widgets/selection_app_bar.dart
  the batch bar's onLabel is passed null, so no control is drawn
```

`F118`'s log names what the wiring is: one function computing
`Map<labelId, LabelCoverage>` from the selection and `F128`'s answer,
and one callback pair calling `addLabel`/`removeLabel` through `_run`.
Its review adds four hazards the wiring has to meet.

# Goal

A person with notes selected can add a label to all of them, or take
one off all of them, from the batch bar, and sees which labels the
selection already carries.

# Acceptance Criteria

- The batch bar offers the label action; the sheet's marks come from
  `F128`'s read, with no label name compared in Dart.
- The labels are re-read when the sheet opens, not taken from the
  drawer's copy, so a label made elsewhere since is listed.
- A tap whose command is refused puts the mark back and says so; the
  tick is not left optimistic.
- A tap refused for some notes under the open sheet does not narrow the
  selection the sheet acts on, or the sheet says that it did — decided
  in preparation, the same way `B057` decides the colour sheet's.
- Removing a label a note carries under a merged id is tested (`B051`).
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F118`'s `40-log.md`, "Escalated", and its review
- `mobile/lib/notes/list/widgets/label_sheet.dart`,
  `mobile/test/notes/list/label_sheet_test.dart`
- `frontend/lib` — the old client's label sheet over a selection
