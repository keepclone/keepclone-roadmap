# Take the caret out of the title when the body takes it back

# Abstract

A note can show two carets. The title's field keeps Flutter focus after the
body takes the note's caret, so it goes on painting a cursor of its own
while a body line carries the real one.

# Context

`B026` settled the rule this breaks — **one caret, not two** — and built
half of it. `_onTitleFocusChanged` fires when the title takes focus and
clears the body's selection, so the caret cannot be in both. Nothing does
the reverse: AppFlowy places a selection from a tap in the body **without
moving Flutter's focus**, so `_titleFocus.hasFocus` is still true
afterwards and the `TextField` goes on drawing its cursor.

It was found on a device during `F066`, on 2026-09-09, and read off the
accessibility tree twice:

```text
                        title node   formatting
caret in the title      focused      disabled
after tapping a line    focused      enabled     <- the node did not move
```

The screen already knows better everywhere else. `canFormat` is
`editorState.selection != null`, and that is the authority on where the
note's caret is; the formatting button flips correctly in the reading
above. Only the title's own node disagrees.

**`F066` worked around it rather than fixing it**, deliberately: its clear
button is gated on `hasFocus && selection == null` so that a control drawn
over the title is not offered on a title the caret has left. That is a
gate on one control. The field itself still holds focus, still paints, and
is still the wrong thing for the next control to ask. The trap is written
down — `editor-screen.md`, "The title's focus node outlives the caret it
took" — which is what this task would retire.

It shows most clearly on a checklist note, because `F067` draws a cross on
the line the caret is in: that cross and the title's cursor are on screen
together, which is the picture that started this.

## What is open

- **Which of the two fixes.** A listener on `selectionNotifier` that
  unfocuses the title is the mirror of `_onTitleFocusChanged` and makes
  the node honest, but it moves focus while AppFlowy holds the IME — and
  this screen already carries three traps about the keyboard being torn
  down and not coming back (`B013`, and both `editable_text` traps on
  `editor-screen.md`). Stopping the title from painting a cursor
  (`showCursor`) risks nothing and fixes only the picture.
- **What Keep does.** Not checked on a device: whether its title keeps a
  visible cursor while the body is being typed in.
- **Whether `F066`'s gate goes back to `hasFocus` afterwards.** If the
  node becomes honest, the pair is redundant; if only the painting is
  fixed, the pair has to stay and the trap stays with it.
- **How this meets `B030`**, which asks whether a note that refuses edits
  should take a caret at all. Both edit when the title may hold focus, and
  the two are best decided together rather than in sequence.

# Goal

**A note shows one caret.** When the body takes it, the title stops drawing
one, and whatever the screen asks about where the caret is gives the same
answer wherever it is asked from.

# Acceptance Criteria

```yaml
- given: a note whose title has the caret
  when:  a line in the body is tapped
  then:  the title draws no cursor, and the only caret on screen is the
         body's

- given: a note showing its checkboxes, with the caret in the title
  when:  the body takes the caret through the `+ List item` row
  then:  the same, in the frame the line appears in

- given: the caret in the body
  when:  the title is tapped
  then:  the body's selection goes, exactly as it does today (`B026`)

- given: a soft keyboard on screen and the caret in the title
  when:  the caret moves to the body
  then:  the keyboard stays up, and the note takes what is typed next
```

- A widget test drives the caret by setting `editorState.selection`
  rather than by tapping the editor: a tap moves focus in a widget test
  and does not on a device, which is exactly what hid this.
- Checked by hand on a device, because the second cursor is a picture no
  widget test reads.
- `editor-screen.md`'s trap "The title's focus node outlives the caret it
  took" is retired or rewritten to say what now holds.

# Evidence

- `F066`'s execution log, 2026-09-09: the device readings above, and the
  screenshot of a checklist note carrying the title's cursor and `F067`'s
  line cross at once
- `frontend/doc/architecture/editor-screen.md` — "One caret, not two" in
  the formatting section, and the trap that says it does not hold
- `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart` —
  `_onTitleFocusChanged`, which is the half that exists, and `canFormat`,
  which is the authority it is not asked against
- `B026` — the task that stated the rule and built the one direction
