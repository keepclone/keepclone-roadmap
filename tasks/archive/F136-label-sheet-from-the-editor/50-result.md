# Result — F136

## Commit

```text
feat(editor): open the note's label sheet from its chips and its menu

A label chip and the more sheet's Labels said "not built yet", where
the old client opened its label screen for the one note from each and
Keep does the same. They open the batch bar's label sheet over the
open note, sent over the screen's own client so each write re-reads
the note and the chips follow it while the sheet is open; a label
made there is offered by the # picker after.

Closes F136
```

## Summary

The editor gains an edge to `labels` through `open_label_sheet.dart`
alone and calls it over `[noteId]` from the chips and a dedicated
`Labels` row in the more sheet. The sheet, its actions and its open
function are F129's, unchanged. Where to look: `_openLabels` and
`_sendEach` in `note_editor_screen.dart`, and why the sheet is handed
`widget.core` (the new trap in `mobile/doc/architecture/editor.md`).

## Changes

```yaml
lib:
  mobile/lib/notes/editor/note_editor_screen.dart:
    _openLabels — guarded by _labelling, reads then opens the sheet
    over the one note with widget.core; a failed read is a snackbar on
    the editor; on close re-reads the # picker's labels at once
    (_rereadLabels). _sendEach — the run, one
    send per id, refusals collected. The chips' onTap and the bar's
    onLabels call it.
  mobile/lib/notes/editor/widgets/editor_bottom_bar.dart:
    onLabels; the more sheet's Labels is its own row, the other three
    stay not built; the trashed branch is unchanged (no Labels row)
test:
  mobile/test/notes/editor/note_editor_screen_test.dart:
    group "the label sheet over the open note", nine tests; the
    fake answers LabelsCarried, AddLabel/RemoveLabel (raising a Local
    NoteChanged as the core does, or refusing) and CreateLabel
docs:
  mobile/doc/architecture/editor.md: the remote reconcile counts a
    NoteChanged this editor did not send, another surface's included;
    a trap on why the sheet gets the screen's client
  mobile/doc/architecture/labels.md: the editor as the sheet's second
    host, one note, Label note, All or None; what the editor supplies
  mobile/doc/slices/editor/editor.md: its edges, labels among them
  mobile/doc/slices/labels/labels.md: the editor as a caller of the
    open port
registry:
  mobile/doc/slices/editor/meta.yml: editor -> labels via
    open_label_sheet.dart
```

## Tests

```yaml
fvm dart format .:    0 changed
fvm flutter analyze:  No issues found
fvm flutter test:     +1123 on 9cb4bf5, All tests passed
cairn arch check:     10 core notices as the baseline, none in mobile/
grep label_sheet in list/widgets:            nothing
grep list|editor imports in notes/labels:    nothing
grep 'Labels' in editor_bottom_bar.dart:     one line, the Labels row
```

Each of the nine load-bearing tests was seen red under its mutation
(40-log.md). Not run on a device.

## Documentation

Updated as above. `mobile/doc/slices/list/*` is untouched: the list's
edge to `labels` already names the open function. The index lines in
`mobile/doc/architecture.md` describing `labels` as "the labels
screen" predate this task and were left.

## Follow-up

None filed.
