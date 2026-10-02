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
mobile/lib/core/core_editor.dart:1-111
  openNote, closeNote, note, edit, undo, redo, holdCaret, resolveCaret,
  attachmentBytes - no command asks whether a mark is on
```

A line's heading is on the answer, so the shell can draw it exactly. A
mark is not: with a selection the marks are the selected spans', and
with a bare caret it is the session's pending toggle — state inside
`application/editor.rs` that nothing on the wire reports. The shell may
not compute it, because deciding what a caret inherits from the spans
around it is the document's rule and not a shell's
(`mobile/doc/architecture/editor.md`, *Where the rules are not*).

Keep shows the on-state; so did `frontend/`, over AppFlowy's own
toolbar. A person cannot tell whether the next character will be bold
until they type it.

The footprint is `B041`'s and `F122`'s: a message, the committed
generated halves, the Dart files and the fake's replay; `api.rs` gains
nothing.

# Goal

The three character controls are drawn on exactly when typing now would
produce that mark, and the answer comes from the core.

# Acceptance Criteria

- The core answers, per open note, whether bold, italic and underline
  are on for the current selection or caret — a selection reads its
  spans, a bare caret reads the session's pending toggle.
- `_Character` takes the flag and paints the same fill `_Block` does.
- The answer changes when the caret moves, when a toggle is pressed and
  when a remote edit lands, without a second round trip per keystroke.
- A widget test asserts the fill for a caret inside a bold run and for
  one outside it.
- `cd core && cargo test` and `cd mobile && fvm flutter analyze`,
  `fvm flutter test` are clean.

# Evidence

- `F113`'s `50-result.md` — the on-state is missing and `mark_is_on` is
  a bridge change
- `mobile/lib/notes/editor/widgets/markup_toolbar.dart:43-81` — the
  heading buttons take `on:`, the character buttons do not
- `mobile/lib/core/core_editor.dart` — the commands that exist
- `F122` — the other message the editor's answer is gaining
