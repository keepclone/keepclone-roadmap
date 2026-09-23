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

Open:

- The editor draws its chips from its own copy of the note
  (`_editor.labels`). Whether they follow each tap while the sheet is
  open, or catch up when it closes, is preparation's call; either way
  they come from the core's answer, not from what the sheet ticked.
- A bottom sheet (`F129`'s) or a full screen (the old client's
  `LabelsScreen.select`) — one answer for both surfaces, settled in
  `F129`'s preparation and followed here.

# Goal

A person with a note open taps one of its label chips, or picks Labels
from the more menu, and gets the same label sheet the batch bar opens,
over that one note: every active label, ticked where the note has it,
a tap adding or removing it, and a name that is not a label yet
offered for creation.

# Acceptance Criteria

- Tapping a label chip and choosing Labels from the more menu both open
  `F129`'s label sheet over the open note; neither says "not built
  yet".
- The sheet's marks come from `LabelsCarried` with the one note id; no
  label name is compared in Dart.
- After a label is added or removed from the sheet, the editor's chips
  show the note's labels as the core answers them.
- A trashed note's chips and its more menu do not open the sheet: the
  chips are read-only there already, and the trashed menu has no Labels
  row.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean,
  with a widget test driving each entry point.

# Evidence

- `mobile/lib/notes/editor/note_editor_screen.dart:318`,
  `mobile/lib/notes/editor/widgets/editor_bottom_bar.dart:174-185`
- `frontend/lib/notes/presentation/labels/labels_screen.dart`
  (`openLabelSelection`, `LabelsScreen.select`)
- `F128`'s `10-description.md`, "Decided here"
