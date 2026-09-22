# Put the label picker at the caret, not under the note

# Abstract

Typing `#` opens the label picker as a card below the whole body field
rather than beside the caret, so on a long note the matches are off
screen while the person is still typing the name.

# Context

```yaml
mobile/lib/notes/editor/note_editor_screen.dart:257-263
  InlineLabelPicker is a plain child of the Column, after NoteBodyField
  and before NoteLabelChips
mobile/lib/notes/editor/widgets/inline_label_picker.dart:11-61
  a Card holding a ListView of matches; no geometry, no overlay
```

Nothing computes the caret's rectangle, so the picker sits wherever the
column puts it — directly under the body on a short note, and a scroll
away on a long one. Keep draws the same list immediately under the word
being typed, which is what makes it feel like completion rather than a
second control.

`F113` built the picker and left the placement; the matching, the
create-a-label row and the insertion are all correct.

# Goal

The picker appears beside the word the person is typing, and follows it
while they type.

# Acceptance Criteria

- The picker is drawn from the caret's rectangle, immediately under the
  `#` word, and moves with the caret as the query grows.
- Near the bottom of the screen with the keyboard up it stays fully
  visible rather than being clipped.
- Dismissing, choosing and creating a label behave exactly as they do
  today.
- A widget test asserts the picker's position against a caret placed
  low in a long body.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F113`'s `50-result.md` — the picker sits inline rather than at the
  caret
- `mobile/lib/notes/editor/note_editor_screen.dart:257-263` — where it
  is placed
- `mobile/lib/notes/editor/widgets/inline_label_picker.dart:11-61` — no
  positioning of its own
- `F005` and `frontend/` — the behaviour this is measured against
