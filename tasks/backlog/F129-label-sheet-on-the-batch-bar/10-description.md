# Offer the label sheet from the batch bar

# Abstract

The label sheet over a selection is built and tested but the batch bar
offers no label control, because nothing filled its coverage; once the
core answers which labels a set of notes carries, wire it, with the old
client's offer to create a label on the spot.

# Context

On the notes list, with notes selected, the batch bar has pin, colour,
archive and trash — and no label action. Keep's bar has one: it opens
a sheet listing every label, ticked where all selected notes carry it,
marked where some do, and a tap adds the label to all of them or
takes it off all of them. The old client had the same sheet.

```yaml
mobile/lib/notes/list/widgets/label_sheet.dart
  tri-state by label id over the untrashed labels, with its own test;
  its input today is List<Label> plus Map<labelId, LabelCoverage>
mobile/lib/notes/list/widgets/selection_app_bar.dart
  the batch bar's onLabel is passed null, so no control is drawn
frontend/lib/notes/presentation/labels/labels_screen.dart
  LabelsScreen.select, the old client's screen over a selection:
  147          title "Label note" / "Label $count notes"
  345-352      a create row whose submit is _createFromField (182)
  353-357      a Create "<name>" row for a filter no label answers to
  202-212      _createOnNotes: the id the name lands on (a trashed
               label restored, not a second one minted), then that
               label added to every selected note
```

`F118`'s log described the wiring as one function computing
`Map<labelId, LabelCoverage>` from the selection and `F128`'s answer.
`F128` settled the answer differently, so that function is not written
(below). Its review's four hazards still stand, and are the criteria.

## What F128 delivers (2026-09-23)

`F128` is `ready`; its "Decided here" chose a read over a set of notes:
`LabelsCarried { note_ids }` answers every active label, in the order
`Labels` answers them, as `{ id, name, coverage }`, `coverage` one of
`All`, `Some`, `None`. What that means here:

- **The reply is the sheet's state.** No Dart computes coverage over
  the selection, compares names, or drops trashed labels: the core has
  already done all three.
- **The sheet's input is the `LabelsCarried` reply** — the active
  labels with their marks — not `List<Label>` plus a coverage map.
  `showLabelSheet`'s signature changes to take it. Reading it when the
  sheet opens is what meets "a label made elsewhere since is listed".
- **`LabelCoverage` is the generated enum.** `F128` replaces the
  shell's hand-written one in the bindings; the sheet uses the
  generated type.
- **The `CoreClient` seam method for the read is this task's** (`F128`
  plan, V7), with its client test.
- **Creating a label from the sheet is this task's too.** The old
  client's screen over a selection let the person type a name and
  create it on the spot, landing on every selected note; v2 holds
  everything the old client shipped, so the sheet offers it. Whether
  a name is offered for creation is the core's to answer, not a Dart
  fold — the same question `B076` asks of the `#` picker, whose answer
  this should follow.
- **An option for the refusal criterion:** re-run `LabelsCarried`
  after each tap and redraw from it. A refused tap then shows the
  mark the core holds rather than an optimistic tick, and a tap
  refused for some notes shows `Some`. The cost is one read per tap;
  preparation decides.
- **Removing a label under a merged id needs `B051`.** `F128` counts a
  merged id for the surviving label, but `RemoveLabel` writes the id
  it is given, so taking the survivor off leaves the old id and the
  label returns at the next projection. `B051` is the core fix, so it
  is a dependency.

`F136` reuses this sheet over one note from the editor's chips and more
menu, so a sheet-or-full-screen choice made here is its choice too.

# Goal

A person with notes selected can add a label to all of them, take one
off all of them, or create a new label on all of them, from the batch
bar, and sees which labels the selection already carries — every mark
as the core answers it.

# Acceptance Criteria

- The batch bar offers the label action; the sheet is drawn from
  `F128`'s `LabelsCarried` reply over the selected ids, with no label
  name compared, no coverage counted and no label filtered in Dart.
- `LabelsCarried` is read when the sheet opens, not taken from the
  drawer's copy, so a label made elsewhere since is listed.
- The sheet uses the generated `LabelCoverage`; `CoreClient` gains the
  read, with a client test.
- A name no label answers to can be created from the sheet, and the new
  label lands on every selected note; a trashed label of that name is
  restored rather than duplicated (the core's `CreateLabel` does this).
- A tap whose command is refused puts the mark back and says so; the
  tick is not left optimistic.
- A tap refused for some notes under the open sheet does not narrow the
  selection the sheet acts on, or the sheet says that it did — decided
  in preparation, the same way `B057` decides the colour sheet's.
- Removing a label a note carries under a merged id is tested, and
  takes it off (`B051`).
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F118`'s `40-log.md`, "Escalated", and its review
- `F128`'s `10-description.md`, "Decided here", and its `30-plan.md`
  (V7)
- `mobile/lib/notes/list/widgets/label_sheet.dart`,
  `mobile/test/notes/list/label_sheet_test.dart`
- `frontend/lib/notes/presentation/labels/labels_screen.dart` —
  `LabelsScreen.select`, `_createFromField`, `_createOnNotes`
