# Open the note's label sheet from the editor's chips and its more menu

# Abstract

In the mobile editor a label chip and the more menu's Labels entry both
say "not built yet", where the old client opened its label screen for
the one note from each; the batch bar's label sheet over a set of one
is that screen.

# Context

```yaml
mobile/lib/notes/editor/note_editor_screen.dart:315-319
  NoteLabelChips(onTap: () => sayItIsNotBuiltYet(context, 'Labels'))
mobile/lib/notes/editor/widgets/editor_bottom_bar.dart:174-185
  the more menu's 'Search in note', 'Copy', 'Send', 'Labels' rows,
  each ending in sayItIsNotBuiltYet
frontend/lib/notes/presentation/labels/labels_screen.dart:11-31
  openLabelSelection(noteIds): one route for three surfaces — the
  editor's more menu, the chips under its body, the list's selection
  bar; the first two pass the one note they are open on
  147: titled "Label note" over one; 335: an "Enter label name"
  filter; 345-357: a create row, and Create "<name>" for a filter no
  label answers to; a checkbox per label, ticked where the note has it
frontend/lib/notes/presentation/note_editor/note_editor_screen.dart:593
  the chips' onOpenLabels -> openLabelSelection(noteIds: [noteId])
frontend/lib/notes/presentation/note_editor/widgets/editor_bottom_bar.dart:398-399
  NoteAction.labels -> openLabelSelection(noteIds: [noteId])
```

Keep does the same: tapping a label chip on an open note, or choosing
Labels from its menu, lists every label with a checkbox, ticked where
the note has it, with a field that finds a label or creates one.

Known:

- The old client had it, and v2 holds everything the old client
  shipped, so leaving it out is not an option.
- `F128` decided the read: `LabelsCarried { note_ids }` answers every
  active label with its id, name and coverage, and one note is a set of
  one — its Decided here names "the editor's future label screen" as a
  caller. Over one note, coverage is only `All` or `None`.
- `F129` wires the label sheet from the batch bar, including the create
  offer and the core's answer after a refusal. This task reuses that
  sheet for one note, so it follows `F129` and adds no second sheet.

## Decided in preparation (defaults, open to veto in `30-plan.md`)

- **The sheet moves into the `labels` slice.** `F129` builds it in
  `lib/notes/list/`, and the list already reaches the editor; an
  editor → list edge would be a cycle. `labels` reaches only the core,
  and both the list and the editor reach it through the sheet, its
  actions and the one function that reads and opens it — the old
  client's `openLabelSelection`, one route for all three surfaces.
- **The chips follow each tap live.** A write on a note an editor
  holds open raises `NoteChanged` for it, and the editor re-reads on
  every one it did not send itself, so the sheet's writes, sent over
  the screen's `CoreClient` rather than the editor's, redraw the chips
  from the core's answer. The editor's session code gains nothing.
- **Both surfaces get `F129`'s modal bottom sheet**, titled
  `Label note` over one note. Over one note the core answers only
  `All` or `None`; the sheet draws what it is given.
- **A label made in the sheet is offered by the `#` picker after it**:
  the editor drops its cached list of labels when the sheet closes.

# Goal

A person with a note open taps one of its label chips, or picks Labels
from the more menu, and gets the same label sheet the batch bar opens,
over that one note: every active label, ticked where the note has it,
a tap adding or removing it, and a name that is not a label yet
offered for creation.

# Acceptance Criteria

- Tapping a label chip and choosing Labels from the more menu both open
  `F129`'s label sheet over the open note, titled `Label note`; neither
  says "not built yet". A read that fails opens nothing and says so on
  the editor.
- The sheet's marks come from `LabelsCarried` with exactly the one note
  id; a tap sends one `AddLabel` or `RemoveLabel` for that note and no
  other. No label name is compared in Dart.
- After a label is added or removed from the sheet, the editor's chips
  show the note's labels as the core answers them, while the sheet is
  still open.
- A label created from the sheet is offered by the `#` picker after.
- A trashed note's chips and its more menu do not open the sheet: the
  chips are read-only there already, and the trashed menu has no Labels
  row.
- The sheet, its actions and its open function live in
  `lib/notes/labels/`, which imports nothing of the list or the editor;
  the registry names the editor → labels edge, and `cairn arch check`
  reports nothing new in `mobile/`.
- `cd mobile && fvm dart format .`, `fvm flutter analyze` and
  `fvm flutter test` are clean, with a widget test driving each entry
  point.

# Evidence

- `mobile/lib/notes/editor/note_editor_screen.dart:318`,
  `mobile/lib/notes/editor/widgets/editor_bottom_bar.dart:174-185`
- `frontend/lib/notes/presentation/labels/labels_screen.dart`
  (`openLabelSelection`, `LabelsScreen.select`)
- `F128`'s `10-description.md`, "Decided here"
- `mobile/lib/notes/editor/open_note_editor.dart` (`_raised`, `_MineToo`),
  `core/crates/keepclone-core/src/application.rs` (`dispatch`: a write
  on a note an editor holds open raises its `NoteChanged`)
- `mobile/doc/slices/*/meta.yml`: list → editor and list → labels;
  editor and labels → core only
