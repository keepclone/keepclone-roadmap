# F134 — result

## Under a lead

The lead's brief took over these steps of `task-execute`:

```yaml
status changes:  the lead ran `roady task start`; no `roady task` status
                 command was run here (no review), and nothing was
                 committed in the store — the lead commits this
                 directory
commit:          committed on the task branch by permission, no push
escalation:      to the lead; none was needed
```

## Commit

`11197839` on `feat/F134-label-picker-in-a-checklist-row`, from `68bc4230`:

```text
feat(editor): offer the # label picker inside a checklist item

Typing "milk #gro" in a checklist item offered no labels: the picker
read only the body's field, which a checklist does not draw. It now
reads the focused row, ticked or not, and a pick or a create takes the
token off that row, found again by its id, as the body does.

The focus moving from one row to another reached no listener, so the
editor now notifies when a row gains or loses the focus.

Closes F134
```

## Summary

The screen's picker read `#token` only from the body's field. It now
reads the field holding the focus: the body's, or the focused row's.
The token travels with the id of the row it came from, and after the
label is taken the row is looked up by that id and the token removed
through its controller, so the delete goes down the row's keystroke
path. Everything else (the ask, the overtaken-answer guard, create,
pick, the sentences) is the body's one path. The editor now notifies
its listeners whenever a row gains or loses the focus, so a move
between rows reaches the screen.

## Acceptance Criteria

| Criterion | Evidence |
| --- | --- |
| `#` in a row, ticked or not, shows the picker | tests "a token typed in an item is asked …" and "… in a ticked item is offered …": asked `['gro']`, rows `Create "gro"`, `Groceries`. Red on the base: `Expected: ['gro'] Actual: []` |
| A pick puts the label on and takes the token off that row only | test "a pick puts the label on the note …": `AddLabel l-groceries`, one edit `deleteText(at: 15, end: 19)`, items `['eggs #gro', 'milk ']` — the other item spells the same token at the same offset. Red on the base (no picker) |
| Create from a row as in the body | "a create in use ends on the label holding the name …": AddLabel with the carried id, token off, no sentence. "a create refused otherwise is said …": sentence shown, token kept, no AddLabel, no edit sent. "an item another device deleted while a create was out …": label goes on, the item that moved onto the deleted item's line keeps its `#gym`. All red on the base |
| Focus moving closes or re-offers | "the focus moving on to an item with no token …" (picker gone) and "… with a token … asks about that token" (asked `['gro', 'wo']`, rows `Create "wo"`, `Work`). Both failed with the screen change alone and no signal (`Found 1 widget with type "InlineLabelPicker"`; `Actual: ['gro']`) |
| The body's picker behaves as before | the 16 body tests in `note_editor_hashtag_test.dart` pass on the base and on the branch, their assertions unedited (only the shared `_Account` gained a checklist mode) |

## Changes

```yaml
mobile/lib/notes/editor/note_editor_screen.dart:
  `_TokenAt` (a token and the row id it came from, null for the body);
  `_underCaret` reads the body or `rows.focused`; `_rowsChanged` asks
  on the editor's notifications in checklist mode; `_takeOff` writes
  the body or the row found by id, only where it still spells the token
mobile/lib/notes/editor/open_note_editor.dart:
  `_rowFocused` notifies on every focus change of a row; what it sends
  (one CaretMoved) is unchanged
mobile/test/notes/editor/note_editor_hashtag_test.dart:
  a checklist mode on `_Account` (items with ids and ticks) and eight
  row tests
mobile/doc/architecture/editor.md:
  the picker section names rows (read from, asked, taking off by id,
  the slot under the checklist); a trap "The focus moving between two
  rows is said by the editor, not by a `Focus`"
```

## Tests

```yaml
fvm dart format .:      0 changed
fvm flutter analyze:    No issues found!
fvm flutter test:       +1956, All tests passed!
cairn arch check:       no findings
emulator:               not used (the plan needs none)
frames:                 artifacts-1119783/ — F134-{light,dark}-0-unticked.png
                        (caret after "milk #gro") and -1-ticked.png (caret
                        in the ticked "coffee #gro"), Create "gro" over
                        Groceries and Grocery run; scratch test beside them
```

The frames show what veto 2 accepted: the picker is drawn under the
ticked section, away from the row typed in. That is `B044`'s.

## Documentation

`mobile/doc/architecture/editor.md` as above. `labels.md` and
`doc/prototype.md` say nothing body-only and were left alone.

## Follow-up

None filed. `B044`'s preparation has to place the picker for a row too
(already noted in the log by the lead).

# Noticed
- mobile/doc/architecture/editor.md, the # picker paragraph: one line left unwrapped at 94 characters (reviewer, nit; left as is, not re-reviewed).

Tip after the rebase onto 1b7450d6: `3d04d23a` (the same change; the frames were drawn at `11197839`).
