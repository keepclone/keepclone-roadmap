
- 2026-10-09 lead: prepared shell-only with no signal; defaults in the veto table (the token comes off the row as in the body; the picker keeps the body's slot until B044). Noted for B044's preparation: its placement must work for a checklist row too. Ready, not started (the maintainer asked for no new starts).

## Execution

Branch `feat/F134-label-picker-in-a-checklist-row`, cut from `68bc4230`.
The plan was written at `8d61bb13`; the five commits since touch only
`core/`, so nothing under `mobile/` moved.

Assumptions, checked against the tree:

```yaml
labelsMatching / createLabel / addLabel take no row:  held (open_note_editor.dart, addLabel, createLabel, labelsMatching)
a write to a row's controller.value reaches the core:  held — the pick test sees deleteText(at: 15, end: 19) sent after the pick
_rowsFocus hears nothing on a row-to-row move, and _rowFocused notifies nothing:
  held, with a gap the plan did not name. The CaretMoved that
  _rowFocused sends notifies when its answer lands (_applied), so a
  first move after typing reached the screen without any signal. A
  second move with nothing typed between sends no CaretMoved
  (_lastSentCaretMove) and reached nothing. The focus tests are
  written as a second move for that reason; without the signal they
  failed (below)
rows.focused / rows.drawing(id) reachable from the screen: held (OpenNoteEditor.rows is public)
a tap on a picker tile keeps the row's focus: held — the pick and create tests take the token off the row the picker was read from
every non-context row has a field: held (_showRows keeps a field for every row with !row.context)
checklistOf / rowOf build the fake core's checklist: held; rowOf(line, id:) names the ids the deleted-row test needs
```

Red, before the change (the eight row tests, the 16 body tests green):

```text
Expected: ['gro']  Actual: []                      (unticked item, ticked item)
The finder "Found 0 widgets with key [<'pick-l-groceries'>]" ... could not find any matching widgets.
The finder "Found 0 widgets with text "Create "groceries""" ...  (and "gym", twice)
the focus moving on ... closes the picker:   check(drawnBefore).equals(1) failed — no picker was ever drawn
the focus moving on ... asks:  Expected: ['gro', 'wo']  Actual: []
```

With the screen reading the row but no focus signal, the two focus
tests failed, which is what the signal is for:

```text
closes the picker:  Expected: no matching candidates  Actual: Found 1 widget with type "InlineLabelPicker"
asks:               Expected: ['gro', 'wo']  Actual: ['gro']
```

A first version of those two tests moved the focus once after typing
and passed without the signal (the CaretMoved answer's notification);
they now move it twice.

Frames: `artifacts-1119783/` in this task's directory, drawn from
`11197839` with the scratch test beside them.

- 2026-10-09 lead: the executor reported, marked no escalation, that one plan assumption held only in part (a second focus move with nothing typed reached no listener) and added a focus notification with nothing new sent to the core. Lead's judgment: inside the plan's Boundaries ("a signal for focus may be added"); no RFC.

- 2026-10-09 lead, review round 1: exit accept, 0 blocking findings, 1 nit (in the result under Noticed), no RFC; the reviewer ran every probe itself.
- 2026-10-09 lead: rebased onto 1b7450d6 (main after T062) with no conflict; tip 3d04d23a on feat/F134-label-picker-in-a-checklist-row. The frames under artifacts-1119783/ were drawn at the pre-rebase tip 11197839, the same change. After the rebase: dart format 0 changed, flutter analyze clean, flutter test +1959 all passed, cairn arch check no findings. Accepted.
