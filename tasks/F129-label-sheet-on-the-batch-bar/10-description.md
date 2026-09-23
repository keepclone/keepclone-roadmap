# Offer the label sheet from the batch bar

# Abstract

The label sheet over a selection is built and tested but the batch bar
offers no label control, because nothing filled its coverage; once the
core answers which labels a set of notes carries, wire it, with the old
client's filter field and its offer to create a label on the spot.

# Context

On the notes list, with notes selected, the batch bar has pin, colour,
archive and trash — and no label action. Keep's selection offers one:
it lists every label, ticked where all selected notes carry it, marked
where some do, and a tap adds the label to all of them or takes it off
all of them; a tap on a marked row applies to all. The old client had
the same screen.

```yaml
mobile/lib/notes/list/widgets/label_sheet.dart
  tri-state by label id over the untrashed labels, with its own test;
  its input today is List<Label> plus Map<labelId, LabelCoverage>
mobile/lib/notes/list/widgets/selection_app_bar.dart
  the batch bar's onLabel is passed null, so no control is drawn
frontend/lib/notes/presentation/labels/labels_screen.dart
  LabelsScreen.select, the old client's screen over a selection:
  147          title "Label note" / "Label $count notes"
  318-338      the app bar is a filter field, "Enter label name", not
               autofocused; the rows are LabelIndex.matching(_filter),
               narrowed as the person types
  345-352      a create row whose submit is _createFromField (182)
  353-357      a Create "<name>" row for a filter no label answers to
  202-212      _createOnNotes: the id the name lands on (a trashed
               label restored, not a second one minted), then that
               label added to every selected note
```

`F118`'s log described the wiring as one function computing
`Map<labelId, LabelCoverage>` from the selection and `F128`'s answer.
`F128` settled the answer differently, so that function is not written
(below). Its review's hazards still stand, and are the criteria.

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
  Reading it when the sheet opens is what meets "a label made
  elsewhere since is listed".
- **`LabelCoverage` is the generated enum.** `F128` replaces the
  shell's hand-written one in the bindings; the sheet uses the
  generated type.
- **The `CoreClient` seam method for the read is this task's** (`F128`
  plan, V7), with its client test.
- **Creating a label from the sheet is this task's too.** The old
  client's screen over a selection let the person type a name and
  create it on the spot, landing on every selected note; v2 holds
  everything the old client shipped, so the sheet offers it.
- **Removing a label under a merged id needs `B051`**, which is done:
  `RemoveLabel` takes off every id resolving to the label it names.

`F136` reuses this sheet over one note from the editor's chips and more
menu, so the shape chosen here is its shape too.

## Decided by the maintainer (2026-09-23, after preparation)

- **The sheet keeps a filter field** (V5 flipped). The old client's
  screen over a selection had one, `Enter label name`, and v2 keeps
  every feature the old client shipped. It is a plain display filter:
  a case-insensitive substring match over the names the reply shows,
  the one the editor's `#` picker already does. It decides only which
  rows are drawn, never whether two names are one label, so it is not
  the identity fold that the trap "A label name is folded by the
  document crate, never by `name_order`" and `B076` forbid; `B076`'s
  open question about `_matches` is answered the same way for the
  picker. The typed text is also what the create row offers.
- **The sheet lives in the `labels` slice from the start.** `F136`
  opens it from the editor, and the registry has no editor → list edge
  (a list ↔ editor cycle `cairn arch check` cannot see). So the sheet,
  the class holding what it does and the one "read, then open"
  function are built in `mobile/lib/notes/labels/`, reaching only the
  core. The list already reaches `labels`, so it gains a port and no
  edge; the editor gains its one edge in `F136`, which then moves
  nothing (its plan's V2 alternative).

## Decided in preparation (defaults, open to veto in `30-plan.md`)

- **A modal bottom sheet**, as `F118` built it and as the colour sheet
  is: the list stays under it and it applies live. Keep and the old
  client push a full screen; see the plan's V1.
- **Every tap re-reads `LabelsCarried`** and redraws from it: a refused
  tap shows the mark the core holds, a tap refused for some notes shows
  `Some`. No tick is optimistic; one local read per tap is the cost.
- **Create is offered for any non-empty name**, sent as typed; the
  shell does not decide whether a name is taken. The core's
  `LabelNameInUse` becomes the labels screen's sentence. This follows
  `B076`'s shape B without its mapping to the existing label, which
  needs an id the refusal does not carry.
- **The sheet acts on the ids it was opened over**, and a refusal is
  said inside the sheet; the list's selection is not narrowed by it.

# Goal

A person with notes selected can add a label to all of them, take one
off all of them, or create a new label on all of them, from the batch
bar, narrowing the labels by typing part of a name, and sees which
labels the selection already carries — every mark as the core answers
it.

# Acceptance Criteria

- The batch bar offers `Label`. Its press reads `LabelsCarried` over
  the selected ids and opens the sheet from that reply; a read that
  fails opens nothing and says so on the list.
- The sheet draws every entry of the reply, in the reply's order, each
  marked by its generated `LabelCoverage`, under `Label N notes`
  (`Label note` for one). No label name is compared for sameness, no
  coverage counted and no label dropped in Dart; the drawer's copy of
  the labels is not read.
- One field above the rows, `Enter label name`, not autofocused:
  typing narrows the rows to the reply's entries whose name contains
  the typed text, case ignored, in the reply's order, each keeping
  the mark the core answered; clearing it draws them all again.
- A tap on an `All` row sends `RemoveLabel`, on a `Some` or `None` row
  `AddLabel`, once per note the sheet was opened over, with the list's
  view paused for the run and drained once; then `LabelsCarried` is
  read again and the marks are drawn from that answer alone. While a
  tap is out, no row and no create takes another.
- A tap refused for every note leaves the mark the core answers, and a
  sentence inside the sheet says so. A tap refused for some shows the
  core's `Some`, says how many could not be done, and the next tap
  still acts on every note the sheet was opened over.
- While the field holds text, a `Create "<what was typed>"` row
  offers it, whatever rows are listed. Tapping it or submitting the
  field sends `CreateLabel` as typed; the id it answers is added to
  every note, the marks are re-read, and the field clears.
  `LabelNameInUse` says `"<what was typed>" already exists` and keeps
  the field as typed, with nothing else sent; an empty field sends
  nothing. A trashed label of that name comes back (the core's
  `CreateLabel` does this).
- A removal sends the id `LabelsCarried` answered; that it takes off a
  merged id too is `B051`'s core test, not a shell test.
- `CoreClient` gains the read, with a client test; the sheet takes the
  ids it acts on, so one note id opens it unchanged (`F136`).
- The sheet, its actions and the read-then-open function are in
  `mobile/lib/notes/labels/` and import nothing of `notes/list` or
  `notes/editor`; the list opens it through that function over its
  own `widget.core`, and `cairn arch check` reports nothing new.
- `cd mobile && fvm dart format .`, `fvm flutter analyze` and
  `fvm flutter test` are clean.

# Evidence

- `F118`'s `40-log.md`, "Escalated", and its review
- `F128`'s `10-description.md`, "Decided here", and its `30-plan.md`
  (V7)
- `B076`'s `10-description.md`, shapes A and B
- `mobile/lib/notes/list/widgets/label_sheet.dart`,
  `mobile/test/notes/list/label_sheet_test.dart`
- `mobile/doc/architecture/labels.md`, "The three refusals"
- `frontend/lib/notes/presentation/labels/labels_screen.dart` —
  `LabelsScreen.select`, its filter field (318-338),
  `_createFromField`, `_createOnNotes`
- `mobile/lib/notes/editor/widgets/inline_label_picker.dart` —
  `_matches`, the display filter already in the shell
- `F136`'s `30-plan.md`, "Placement" and V1/V2
- `core/doc/architecture/application-api.md`, the trap "A label name is
  folded by the document crate, never by `name_order`"
