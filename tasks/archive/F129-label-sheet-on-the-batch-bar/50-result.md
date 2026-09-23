# Result — F129

## Commit

```text
feat(labels): label a selection from the batch bar, as the core counts it

The batch bar had no label control: the sheet was built but nothing
could say which selected notes carry each label. The core answers that
now (LabelsCarried), so the bar's Label reads it and opens the sheet,
which lives in the labels slice so the editor can open it too.

Every mark is the core's answer, read again after each tap and create;
nothing ticks on the tap. The old client's "Enter label name" field
narrows the rows by a case-ignoring substring and offers to create
what was typed, sent as typed; the core says whether it is in use.
Refusals are said inside the sheet, the next tap acts on every note
it opened over, and a second tap while one is out sends nothing.

Closes F129
```

## Summary

The batch bar offers `Label`. Its press reads `LabelsCarried` over the
selected ids and opens a modal sheet from that reply; a failed read
opens nothing and is said on the list. Where to look:

- `mobile/lib/notes/labels/label_sheet_actions.dart` — what the sheet
  sends: read, apply (All → RemoveLabel, Some/None → AddLabel, per
  opened id), create (as typed, then AddLabel with the answered id),
  each followed by a re-read; every sentence.
- `mobile/lib/notes/labels/widgets/label_sheet.dart` — draws the latest
  reply; the filter field is the only `toLowerCase` and only chooses
  rows; `_busy` turns rows off and guards `_send`.
- `mobile/lib/notes/list/notes_list_screen.dart` — `_labelSelection`
  and `_runForTheSheet`: `_run`'s pause/drain without its narrowing or
  snackbar.

## Changes

```yaml
lib:
  mobile/lib/core/core_notes.dart:            labelsCarried(noteIds)
  mobile/lib/notes/labels/label_sheet_actions.dart:  new; RunOverNotes,
    LabelSheetAnswer, LabelSheetActions
  mobile/lib/notes/labels/open_label_sheet.dart:     new; read, then open
  mobile/lib/notes/labels/widgets/label_sheet.dart:  moved from
    list/widgets/; reply-driven, filter field, create row, notice
  mobile/lib/notes/list/notes_list_screen.dart:  onLabel wired over
    widget.core; the sheet's run
test:
  mobile/test/core/core_client_test.dart:        the read's client test
  mobile/test/notes/labels/label_sheet_test.dart:  moved; new input
  mobile/test/notes/labels/label_sheet_actions_test.dart:  new
  mobile/test/notes/list/notes_list_label_test.dart:  new; own fake
    counting coverage from each note's labels
  mobile/test/auth/no_secret_is_rendered_test.dart:  the batch-bar walk
    opens the sheet, taps a row and creates, answered and refused
docs:
  mobile/doc/architecture/labels.md:      "The label sheet over a set
    of notes" (SD, what it decides, read/re-read, ids, filter, create,
    sentences)
  mobile/doc/architecture/notes-list.md:  "The label sheet's marks are
    the core's answer" rewritten for the wired bar and its run; the
    colour sheet paragraph names both sheets
  mobile/doc/slices/labels/labels.md:     title, file map, what it
    owns, both ports the list reaches
  mobile/doc/slices/list/list.md:         widgets line, "What is not
    here" sentence removed, its edges
registry:
  mobile/doc/slices/labels/meta.yml:  title and why; core the one edge
  mobile/doc/slices/list/meta.yml:    labels via gains
    open_label_sheet.dart; no new edge
```

## Tests

```yaml
fvm dart format .:     0 changed
fvm flutter analyze:   No issues found
fvm flutter test:      +1110, All tests passed (baseline +1078)
cairn arch check:      identical to the baseline (10 unused-via
                       notices, none under mobile/)
grep lines (plan):     all as expected; `toLowerCase` only in
                       label_sheet.dart's filter, no `toLowerCase() ==`
```

Every load-bearing test in the plan's table was seen red against its
mutation (`40-log.md`, M1–M14 and R2a–R3). Not run on a device.

## Documentation

Updated as listed. `core/doc/architecture/application-api.md` already
describes `LabelsCarried` and is outside this task. `labels_screen.dart`
is unchanged, so the sheet repeats its create sentences.

## Follow-up

- The create sentences live twice (`labels_screen.dart`,
  `label_sheet_actions.dart`); one shared function would need the
  labels screen touched.
