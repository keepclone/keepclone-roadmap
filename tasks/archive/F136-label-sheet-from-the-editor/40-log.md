# Log — F136

## Baseline (branch cut from c8a1578, which carries F129)

```yaml
fvm dart format .:    176 files, 0 changed
fvm flutter analyze:  No issues found
fvm flutter test:     +1110, All tests passed
cairn arch check:     10 findings, all core/ "no import goes through
                      any of its via" notices; nothing in mobile/
```

## The plan against the tree

- **P1's move is nothing.** F129 built the sheet, its actions and
  `open_label_sheet.dart` in `lib/notes/labels/` from the start, and
  the list's `labels` edge already names `open_label_sheet.dart`. What
  P1 leaves is the editor's edge in the registry and the slice pages.
  The list's page and meta are unchanged.
- **The run is the editor screen's own private function**, a loop that
  sends each write once and collects refusals. The list's `actOnEach`
  is the list's, and the editor may not reach it.
- **The more sheet's `Labels` leaves the not-built loop** as its own
  row, calling a new `onLabels` on `EditorBottomBar`. The trashed
  branch of the menu is untouched and has no such row.
- The sheet's `run` parameter is typed `RunOverNotes`, but the editor
  passes a function of that shape and imports only
  `open_label_sheet.dart`, so the edge has one file in its `via`.

## Load-bearing tests, each seen red

All in `mobile/test/notes/editor/note_editor_screen_test.dart`, group
"the label sheet over the open note". Each mutation applied alone,
the named test run alone, red, then reverted and green.

```yaml
- test: a chip reads the one note and opens the sheet on it
  mutation: the chips' onTap back to
            sayItIsNotBuiltYet(context, 'Labels')
  red: "Bad state: No element" (no LabelsCarried sent)
- test: the more sheet's Labels opens the same sheet
  mutation: 'Labels' back in the not-built loop, its own row removed
  red: "Bad state: No element"
- test: a tap in the sheet labels this note and no other
  mutation: noteIds [widget.noteId, widget.noteId]
  red: "Bad state: Too many elements" (two AddLabel)
- test: the chips follow a tap while the sheet is still open
  mutation: in OpenNoteEditor._raised, skip every Local NoteChanged
            (`if (event.origin is Origin_Local) return`)
  red: "Found 0 widgets with type ActionChip ... Home"
- test: a trashed note offers no sheet, from a chip or the menu
  mutation: readOnly: false to NoteLabelChips
  red: "Expected: an empty iterable; Actual:
        (Command.labelsCarried(noteIds: [note-1]))"
- test: a label made in the sheet is offered by the # picker
  mutation: `_labelsOnFile = null` dropped from _openLabels
  red: "Found 0 widgets with key [<'pick-made'>]"
- test: a read that fails opens nothing and says so
  mutation: on a failed read, showLabelSheet over an empty list
            instead of the snackbar
  red: "Expected: no matching candidates; Found 1 widget with text
        Label note"
```

The plan's first mutation for the chips test, "build over `_editor`'s
seam", cannot be written from the screen: the session's client is
`OpenNoteEditor`'s private `_MineToo`, and `OpenNoteEditor` is outside
the Boundaries. Its second, skipping every `Local` `NoteChanged`, is
the one run; it removes the same path the test protects.

A mutation script's revert tripped once on an empty anchor and left
the menu mutation in place; the row was restored by hand, and the
gate's full run after all seven is green. The same happened with the
guard mutation below, restored by hand likewise.

## Review: four low items, and the rebase onto 9cb4bf5

The branch was rebased onto 9cb4bf5 (F131 landed: `lib/auth`,
`main.dart`'s phase route); it applied cleanly, touching none of F131's
files.

- **The `#` picker re-reads on close, rather than only clearing.**
  Clearing alone left a `#token` already under the caret without the
  new label until the next keystroke, since only a body change loads
  the picker's labels. `_rereadLabels` reads them at once.
- **The editor slice page reflowed** to 80 columns; its line 5, a
  link, predates this task and was left.

```yaml
- test: two taps before the read answers open one sheet
  mutation: `if (_labelling) return;` dropped
  red: "Expected: <1>; Actual: <2>" (LabelsCarried sent twice)
- test: a refused tap is said inside the sheet, counted
  mutation: `on CoreRefused` dropped from _sendEach
  red: "Found 0 widgets with text 1 note could not be labelled.
        Try again." (the sheet said the core was unreachable)
- test: a label made in the sheet is offered by the # picker at once
  mutation: on close, `_labelsOnFile = null` only
  red: "Found 0 widgets with key [<'pick-made'>]"
```

That last test replaces the earlier picker test. The note starts as
`milk #g` because the fake answers a fixed body: the sheet's AddLabel
re-reads the note, which rewrote a body typed only into the field.
The guard test calls the chip's `onPressed` twice in one frame, since
a real second tap after a pump already lands on the sheet's barrier.

Gate on 9cb4bf5: format 0 changed, analyze no issues, test +1123 all
passed, `cairn arch check` the same 10 core notices, none in mobile/.
