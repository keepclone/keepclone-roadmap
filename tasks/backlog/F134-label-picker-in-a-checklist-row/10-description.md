# Offer the # label picker inside a checklist row

# Abstract

Typing # in a checklist item offers no labels, though it does in a text
note: someone typing "milk #gro" in a shopping list is not offered
"groceries", and no label is attached. The old client offered the picker
in checklist items too, and so does Keep.

# Context

```yaml
the person:
  in a shopping checklist types "milk #gro" in an item, expecting the
  "groceries" label to be offered as it is in a text note. Nothing
  appears; the text stays "#gro" and no label is attached.
why:
  F113 built the picker against NoteBodyField, the text body's one
  field. F114 gave checklist mode a field per row, and none of them
  feeds the picker.
the old client:
  one body for text and checklist lines alike, and the hashtag picker
  (label_hashtag.dart, hashtag_label_picker.dart) read the caret in
  it, so a checklist line offered it like any other (F005).
```

Keep offers the same `#` completion in a list item as in a text note.

`B044` moves the picker to the caret for the body. The two meet: a
picker placed from the caret's rectangle is what a row needs too, so
whichever lands second reuses the other's placement. Neither needs the
other to start.

Open: what completing a label does to the row's text (the old client
completed the `#word` in the text and attached the label), and which
row's field the picker reads while focus moves between rows.

# Goal

Typing `#` in a checklist item offers the same labels, and the same
create-a-label row, as in a text note.

# Acceptance Criteria

- `#` followed by letters in a checklist row shows the picker's matches
  for them.
- Choosing a match or creating a label behaves as it does in the body.
- Moving focus to another row closes a picker that no longer applies.
- A widget test for a row, seen red first.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F114`'s `50-result.md` — "the # picker in a row"
- `mobile/lib/notes/editor/widgets/inline_label_picker.dart` and
  `note_editor_screen.dart` — the picker tied to the body
- `frontend/lib/notes/presentation/note_editor/widgets/hashtag_label_picker.dart`
  — the old client's picker, reading the caret
- `B044` — the picker's placement
