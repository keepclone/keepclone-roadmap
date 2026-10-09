# Put the label picker at the caret, not under the note

# Abstract

Typing `#` in a note opens the list of label suggestions below the
whole text, or below the whole checklist, rather than under the word
being typed. On a long note the list is a scroll away while the person
is still typing the label's name, so it looks as if nothing opened.

# Context

```yaml
mobile/lib/notes/editor/note_editor_screen.dart:761-767
  InlineLabelPicker is a plain child of the note's Column, after the
  body (NoteBodyField or NoteChecklistBody) and before NoteLabelChips
mobile/lib/notes/editor/widgets/inline_label_picker.dart:22-69
  a Card holding a ListView of the rows, at most 280 x 220 dp; no
  position of its own
```

Nothing reads where the caret is on screen, so the list stands wherever
the column puts it: right under the text on a short note, and a scroll
away on a long one. Since `F134` the same list opens from a checklist
item, and there it stands under the whole checklist.

In Google Keep, typing `#` opens the label suggestions right under the
line being typed. The list moves with that line when the note scrolls.
With the keyboard up, the list fits in the space above the keyboard.
That is what makes it read as completion of the word, not as a second
control somewhere else.

`F113` and `F134` built the list and left its place open. What it
offers, and what a tap on it does, are correct and stay as they are.

Decided (open to veto, `30-plan.md`): when the list does not fit under
the line, it opens on the side of the line with more room, shortened to
fit, as Android's own drop-down lists do.

# Goal

The label suggestions open under the word the person is typing, in a
text note and in a checklist item, and stay with that word.

# Acceptance Criteria

- In a text note the list opens directly under the line being typed,
  at the `#`, held inside the note area when it would not fit. It stays
  there while the word grows, and moves
  down with the line when the word wraps onto the next line.
- In a checklist item, ticked or not, the list opens the same way under
  the item's line.
- Scrolling the note while the list is open moves the list with the
  line.
- The list never covers the top bar, the bottom bar or the keyboard.
  When there is not enough room under the line, for example near the
  bottom with the keyboard up, it opens above the line or is shortened,
  and every row in it can be seen and tapped.
- Which labels are offered, choosing one, creating one, and the list
  closing when the caret leaves the word behave as they do today.

# Evidence

- `F113`'s `50-result.md` — the list sits under the text rather than
  at the caret
- `mobile/lib/notes/editor/note_editor_screen.dart:761-767` — where it
  is placed
- `mobile/lib/notes/editor/widgets/inline_label_picker.dart:22-69` — no
  position of its own
- `frontend/lib/notes/presentation/note_editor/widgets/hashtag_label_picker.dart`
  — the old client drew the list at the caret, below the line or above
  it when there was no room
