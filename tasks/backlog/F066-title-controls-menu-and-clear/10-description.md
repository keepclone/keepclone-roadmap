# Give the title its own controls: the checkbox menu and a clear button

# Abstract

The checkbox menu belongs at the title's top-right corner, not on the app
bar, and the title needs a clear button at the end of its text.

# Context

`F008` put the checklist menu in the app bar, beside pin and archive, and
`ChecklistMenu`'s own doc comment says Google Keep puts the same three
entries in the same place. The screenshots say otherwise: Keep draws a
`more_vert` at the **title's** top-right corner, inside the note's body
column and below the app bar, and it appears and disappears with the
checkbox mode exactly as ours does. The app bar keeps only what acts on the
note as a record.

That is worth more than tidiness. The app bar today carries pin, archive
and — on a checklist — the menu, and the menu is the one control there that
is about the note's *content*. Moving it puts it beside the content it acts
on and leaves the bar with one kind of thing on it.

Second, Keep's title carries a clear button: an `×` at the right of the
title's last line that empties the field in one tap. We have none, and
clearing a wrapped three-line title today is a select-all or a held
backspace.

Both controls want the title's right edge, and the maintainer settled how
they share it on 2026-08-25 against the screenshots:

```
+------------------------------+
| Erbdbr r r r r r r r     :   |   the menu, pinned top-right
| bd F fbrbbdnd good           |
| ugigiguuuuhhhighih  (x) j    |   the clear button, at the end of
+------------------------------+   the last line, wherever it falls
```

They never share a row. The menu is pinned to the corner; the clear button
floats at the end of the text and may sit mid-line when the last line is
short. In Keep the text runs under the clear button rather than reflowing
around it — the screenshot shows a `j` beyond it — so the button is drawn
over the field, not laid out beside it.

The title is a plain `TextField` in `_Header`, riding in the editor's
`header` slot and scrolling with the body. It wraps to any number of lines
(`B017`) and has no line cap, so neither control can be positioned from the
field's own height.

**`B027` rewrites that field first, and both controls are placed against
what it leaves.** It replaces the two-property `InputDecoration` with
`InputDecoration.collapsed`, so there is no decoration left to hang a
`suffixIcon` on and no `contentPadding` to inset — which is what the
drawn-over-the-field placement above already assumed rather than a new
constraint on it. It also states the title's own line box, at 30dp, and the
space above and below the field: the last line's top is then derivable even
though the field's height still is not, and the space above the field
belongs to the header rather than to the title, so the menu's corner is the
field's corner and not the header's.

`ChecklistMenu` already listens to the document root so it appears in the
same frame the boxes do, already answers `readOnly`, and already carries
`SayWhyDisabled` for a note in the trash. The move should keep all three and
change where it is drawn and which glyph it wears: `more_vert`, since the
argument for `Icons.checklist` was that two identical glyphs at opposite
ends of one screen read as one control — and at the title's corner it is no
longer at the opposite end of anything.

# Open Questions

```yaml
when_the_clear_button_shows:
  question: always while the title has text, or only while the title has
    focus
  why_open: Keep's screenshots show it on a focused title; there is no shot
    of an unfocused non-empty title to read the answer off. B026 makes the
    editor track title focus for its own reason, so either answer is
    reachable
what_it_clears:
  question: whether clearing is undoable
  why_open: the title is not part of the editor's document, so the strip's
    undo does not see it. Keep offers no undo on this either
overlap:
  question: what happens when the title's last line is full to the right
    edge
  why_open: the button is drawn over the field, so a full line runs under
    it; whether the field should keep a permanent right inset instead is a
    trade of one always-lost column against occasional overlap. After
    `B027` such an inset is a `Padding` around the field, since the
    decoration it would have been a `contentPadding` on is gone
one_task_or_two:
  question: whether the two controls are separable
  why_open: they are here together because they share the title's right
    edge and the same layout mechanism; if the layout turns out to be
    independent for each, this splits cleanly
```

# Goal

**The title carries the controls that act on it, and the app bar carries
only what acts on the note as a record.**

The checkbox menu is drawn at the title's top-right corner, inside the
note's 16dp column, as a `more_vert`. It appears and disappears with the
checkbox mode in the same frame it does today, offers the same three
entries under the same rules, and refuses the same notes with the same
explanation. The app bar is left with pin and archive.

The title gains a clear button at the right of its last line, which empties
the field and leaves the caret in it. Where the two coincide, the menu holds
the corner and the clear button stays at the end of the text.

# Acceptance Criteria

```yaml
- given: a note showing its checkboxes
  when:  the editor is open
  then:  a more_vert sits at the title's top-right corner, the app bar shows
         only pin and archive, and the menu's three entries behave exactly
         as they do today

- given: a note not showing its checkboxes
  when:  the editor is open
  then:  no menu is drawn anywhere

- given: the checkbox mode is switched on from the add sheet
  when:  the boxes appear
  then:  the menu appears in the same frame, at the title

- given: a note with a title
  when:  the clear button is tapped
  then:  the title is empty, the change is saved like any other title edit,
         and the caret is in the title

- given: a title long enough to wrap to three lines
  when:  it is drawn with the checkbox mode on
  then:  the menu is at the first line's right and the clear button at the
         last line's right, and neither covers the other

- given: a note in the trash, or one sync has frozen
  when:  either control is tapped
  then:  it refuses, and says why, the way the app bar's menu does today
```

- Widget tests drive both controls through the real header: the menu's
  presence follows the document's mode, and the clear button empties the
  field and reports the edit.
- `frontend/doc/architecture/editor-screen.md` and `ChecklistMenu`'s doc
  comment stop saying the menu lives in the app bar.
- `fvm flutter analyze` clean and `fvm flutter test` green.

# Evidence

- User report and decision, 2026-08-25, from screenshots of Google Keep:
  the menu at the title's top-right, the clear button at the end of the
  title's last line, and the `j` that runs under it
- `frontend/lib/notes/presentation/note_editor/widgets/checklist_menu.dart`
  — the control as it stands, its document listener, and the doc comment
  that says the app bar is where Keep puts it
- `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart` —
  `_Header`'s `TextField`, and the `actions:` list the menu is removed from
- `frontend/doc/architecture/editor-screen.md` — the account of what the
  app bar carries
- `B027` — the task that states the title's spacing and its line box and
  takes the `InputDecoration` off the field this one puts controls on
