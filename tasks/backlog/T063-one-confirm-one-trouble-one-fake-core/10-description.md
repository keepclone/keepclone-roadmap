# Keep one yes/no dialog, one trouble widget and one withholding fake core

# Abstract

The notes list and its screens carry three copies of the same yes/no
dialog, two private trouble widgets and, in the tests, three copies of
the withholding fake core. One of each is what the next screen should
find.

# Context

```yaml
yes/no dialog:
  confirm_trash.dart, confirm_delete_forever.dart,
  confirm_label_delete.dart - the same question shape, three times.
_Trouble:
  two private widgets saying a read failed, one on the list and one
  on F120's screens.
_Withholding:
  three test files each hand-write a fake core that holds an answer
  back, to test what lands after a screen moved on.
```

Added 2026-09-23: the sentences for a refused label create
(`LabelNameEmpty`, `LabelNameInUse`) are written twice, in
`mobile/lib/notes/labels/label_sheet_actions.dart:144-145` and
`mobile/lib/notes/labels/labels_screen.dart:197-199`; one copy belongs
with the others this task shares.

Nothing is wrong for the person; the cost is that a fourth screen
copies one of these again, and a fix to one copy (a dialog's wording,
the trouble widget's retry) misses the others. Shared test fakes belong
in `mobile/test/support/` beside `fake_core_client.dart` (`F110`).

`B048` changes what a refused start shows; if it touches `_Trouble`,
whichever lands second works on the one widget.

# Goal

One dialog, one trouble widget and one withholding fake, each used
wherever the copies were.

# Acceptance Criteria

- The three confirm dialogs are one widget taking its sentence and its
  action's name; each call site says the same thing as before.
- One trouble widget serves both screens.
- One withholding fake core in `mobile/test/support/`, used by the
  three tests; no test changes what it asserts.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F120`'s `50-result.md`, Follow-up — the copies
- `mobile/lib/notes/list/widgets/confirm_trash.dart`,
  `mobile/lib/notes/list/notes_list_screen.dart` (`_Trouble`),
  `mobile/test/notes/list/notes_list_selection_test.dart` (`_Withholding`)
- `mobile/test/support/` — `F110`'s shared test support
