# Show the bold, italic and underline buttons as on when they apply

# Abstract

In the editor the heading buttons show as on when the cursor is in a
heading, but the bold, italic and underline buttons never do. A person
cannot tell whether the next character will be bold until they type it,
which Keep shows. Only the app's core knows whether a style is on at the
cursor, and nothing asks it yet.

# Context

```yaml
mobile/lib/notes/editor/widgets/markup_toolbar.dart:43-60,99-129
  _Block takes `on:` and paints colours.secondaryContainer when the
  caret's line carries that heading - Note.lines[] says so
mobile/lib/notes/editor/widgets/markup_toolbar.dart:62-81,133-152
  _Character takes no `on` flag and paints nothing
mobile/lib/core/core_editor.dart:1-118
  openNote, closeNote, note, edit, undo, redo, holdCaret, resolveCaret,
  attachmentBytes, tryPictureAgain - no command asks whether a mark is on
core/crates/keepclone-document/src/session.rs:274-300
  Session::mark_is_on(range, mark) already answers the button's state;
  nothing above the document crate calls it
```

A line's heading is on the answer, so the shell can draw it exactly. A
mark is not: with a selection the marks are the selected spans', and
with a bare caret it is the session's pending toggle — state inside
the core's open-note session that nothing on the wire reports. The
shell may not compute it, because deciding what a caret inherits from
the spans around it is the document's rule and not a shell's
(`mobile/doc/architecture/editor.md`, *Where the rules are not*).

Google Keep shows B, I and U as on when the caret sits in styled text,
and as on for the next typed character once one is pressed with nothing
selected. `frontend/` did the same, over AppFlowy's own toolbar.

Decided: the answer is a read command of its own, not a field on the
edit's answer. The edit's answer is sent without the selection: a caret
move reaches the core as `CaretMoved` with no position, and another
device's edit reaches the screen as a fresh read of the note, with no
edit answer at all. A field there would need a second message change
and would still miss those two cases (`30-plan.md`, V1).

# Goal

While the formatting strip is open, Bold, Italic and Underline are drawn
on exactly when typing now would produce that style, and the answer
comes from the core.

# Acceptance Criteria

- With the caret right after bold text, Bold shows as on, with the fill
  the heading buttons use; with the caret after plain text it shows as
  off. The same holds for Italic and Underline.
- Pressing Bold with nothing selected shows Bold as on at once, before
  anything is typed, and the next character typed is bold. Pressing it
  again shows it off. Moving the caret elsewhere drops the press, and the
  button shows the style of the text at the new place.
- With text selected, a button shows as on only when every selected
  character carries that style.
- The buttons follow the caret moving, typing, a press, an undo or redo,
  and another device's edit landing in the open note. Typing never waits
  for the answer.
- Clear formatting never shows as on.
- When the core cannot answer, all three show as off and the note stays
  editable.

# Evidence

- `F113`'s `50-result.md` — the on-state is missing and `mark_is_on` is
  a bridge change
- `mobile/lib/notes/editor/widgets/markup_toolbar.dart:43-81` — the
  heading buttons take `on:`, the character buttons do not
- `mobile/lib/core/core_editor.dart` — the commands that exist
- `core/crates/keepclone-document/src/session.rs` — `mark_is_on`, the
  rule the answer reads
