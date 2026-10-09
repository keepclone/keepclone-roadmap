# Offer the # label picker inside a checklist row

# Abstract

Typing `#` in a checklist item offers no labels, though it does in a
text note: someone typing "milk #gro" in a shopping list is not offered
"groceries", and no label is attached. A person who labels notes this
way loses it the moment a note shows checkboxes. The old client offered
the picker in checklist items too, and so does Keep.

# Context

```yaml
the person:
  in a shopping checklist types "milk #gro" in an item, expecting the
  "groceries" label to be offered as it is in a text note. Nothing
  appears; the text stays "#gro" and no label is attached. To label
  the note they have to leave the item and open the label sheet.
why it is in v2.1:
  the milestone adds nothing new a person can do. This is not new: the
  picker exists in the note body, and a checklist row is the one place
  a person types where it is missing. It is a way they already have,
  lost by switching the same note to checkboxes.
why:
  F113 built the picker against the body's one field
  (note_editor_screen.dart, `_hashtag` reads `_bodyFocus` and
  `_editor.body`). F114 gave checklist mode a field per row
  (checklist_fields.dart), and none of them feeds the picker.
the old client:
  one body for text and checklist lines alike, and the hashtag picker
  (label_hashtag.dart, hashtag_label_picker.dart) read the caret in
  it, so a checklist line offered it like any other (F005).
Keep:
  offers the same `#` completion in a list item as in a text note.
```

The work is in the Flutter shell only. The picker asks the core
`LabelsMatching`, `CreateLabel` and `AddLabel`, which act on the note,
not on a line, and a row already has its own field whose edits reach
the core as typing does. No core message changes.

Decided: choosing a match or creating a label in a row does what it
does in the body today (`mobile/doc/architecture/editor.md`, "The `#`
picker decides no name's sameness"): the label goes on the note, and
the `#token` comes off that row's text once the core has taken it.
The old client completed the word to `#groceries` instead; the body
settled on taking it off, and a row follows the body.

Decided: the picker reads the row holding the focus, at that row's
caret. Focus moving to another row reads that row instead: a picker
for a `#token` the person has left closes, and a `#token` under the
caret in the new row is offered at once.

Decided: a ticked item offers the picker as an unticked one does. It
has a field and is typed into; the `#` rule is the field's, not the
section's. A greyed context row has no field and offers nothing.

`B044` moves the picker to the caret for the body. Here the picker
stays where the body's is drawn, under the checklist; `B044` places
both when it lands. Neither needs the other to start.

# Goal

Typing `#` in a checklist item offers the same labels, and the same
create-a-label row, as in a text note, and choosing one does what it
does there.

# Acceptance Criteria

- `#` opening a word in a checklist row, ticked or not, shows the
  picker: `Create "<typed>"` and the core's matches for what follows
  the `#`.
- Choosing a match puts that label on the note and takes the `#token`
  off that row, and off no other.
- Creating a label from a row behaves as it does in the body: a new
  label, or the one already holding the name, goes on the note and the
  token comes off the row; a refusal is said and the token stays.
- Moving the focus to another row closes a picker whose token is no
  longer under the caret, and offers the new row's token if it has
  one.
- The body's picker behaves as before.

# Evidence

- `F114`'s `50-result.md` — "the # picker in a row"
- `mobile/lib/notes/editor/note_editor_screen.dart` — `_hashtag`,
  `_bodyChanged`, `_takeOff`: the picker tied to the body's field
- `mobile/lib/notes/editor/checklist_fields.dart` — a field per row
- `frontend/lib/notes/presentation/note_editor/widgets/hashtag_label_picker.dart`
  — the old client's picker, reading the caret
- `B044` — the picker's placement
- a widget test driving a checklist row, seen red before the change
