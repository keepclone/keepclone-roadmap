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
| ugigiguuuuhhhighih   (x)     |   the clear button, on the last
+------------------------------+   line, wherever it falls
```

The menu holds the first line box and the clear button the last.

## What was settled on 2026-09-08

**Both controls are drawn over the field, and neither is laid out beside
it.** In Keep the title's text runs under the clear button rather than
reflowing around it. The field therefore keeps no permanent right inset:
one always-lost column on every line of every title costs more than the
occasional overlap on a last line that runs to the edge.

**The clear button sits at the field's right edge**, not at the end of the
text. Following the text's trailing edge would mean a second, hand-kept
copy of the field's own layout — a `TextPainter` at the field's width, in
the field's style, remeasured on every keystroke — and the last line's
right edge needs no measurement at all: it is what the field's own bottom
edge already reports.

**It is on screen only while the title has focus and something in it.**
Keep's screenshots show it on a focused title, and a note being read carries
no controls over its text. `B026` already gave the screen the title's
`FocusNode`, so the condition is read, not built.

**Clearing is not undoable, and that is not a gap.** The title is one plain
string on the record and not part of the editor's document, so the strip's
undo never saw it. Keep offers no undo on this either.

**The two controls wear different chrome, because they have different
problems.** The menu is a bare `more_vert` with no fill: it sits in a corner
with nothing under it, and a glyph at the strength of the note's own text is
what makes it read as part of the note rather than as chrome parked on it.
The clear button wears the rounded pill every other action wears
(`AppTheme.roundedActions`, note-coloured since `B025`), because it is drawn
over live text and an opaque fill is the only thing that keeps a glyph and
the letters under it from colliding. A last line that runs to the right edge
loses its tail behind the pill; that is what the fill is for.

**While the menu is showing, the clear button steps one control in from
the right edge.** The two controls are 40dp fills on line boxes 30dp apart,
so pinning both to the same edge puts them on top of each other on any title
of one or two lines — which is most titles. Stepping in whenever the mode is
on is one rule that needs no measurement and can never collide, and it reads
as one column down the note's right edge. Stepping in only where the
collision is real would mean laying the field out first to learn its height,
and a threshold in dp somebody has to defend; the cost of the simple rule is
that on a three-line checklist title the `×` is a control's width in rather
than flush.

That also settles it against `F067`, which gives a focused checklist line a
bare `X` in a reserved column at the note's right edge. The two are not one
control drawn twice: one deletes a line and its children, the other empties
a field, and they are drawn as differently as they behave.

**The menu keeps its tooltip and its semantics and changes only its glyph.**
`ChecklistMenu` already listens to the document root so it appears in the
same frame the boxes do, already answers `readOnly`, and already carries
`SayWhyDisabled` for a note in the trash: all three stay. The argument for
`Icons.checklist` was that two identical glyphs at opposite ends of one
screen read as one control — and at the title's corner it is no longer at
the opposite end of anything. Losing the fill also leaves the `noteColour`
`B025` gave it with nothing to colour.

The title is a plain `TextField` in `_Header`, riding in the editor's
`header` slot and scrolling with the body. It wraps to any number of lines
(`B017`) and has no line cap, so neither control can be positioned from the
field's own height — but each can be positioned from an edge the field
reports: the top for the menu, the bottom for the clear button, one line box
tall each. `B027` stated that line box (24sp × 1.25) and replaced the
field's `InputDecoration` with `InputDecoration.collapsed`, so there is no
decoration left to hang a `suffixIcon` on and no `contentPadding` to inset —
which is what the drawn-over-the-field placement already assumed rather than
a new constraint on it.

# Goal

**The title carries the controls that act on it, and the app bar carries
only what acts on the note as a record.**

The checkbox menu is drawn at the title's top-right corner, inside the
note's 16dp column, as a bare `more_vert`. It appears and disappears with the
checkbox mode in the same frame it does today, offers the same three
entries under the same rules, and refuses the same notes with the same
explanation. The app bar is left with pin and archive.

The title gains a clear button on its last line, which empties the field,
records the edit and leaves the caret in it. It is there only while the
title has the caret and text, and it wears the pill the app's other actions
wear. It sits at the field's right edge, or one control in from it while the
menu is showing, so the two never share the same pixels.

# Acceptance Criteria

```yaml
- given: a note showing its checkboxes
  when:  the editor is open
  then:  a more_vert sits at the title's top-right corner with no fill
         behind it, the app bar shows only pin and archive, and the menu's
         three entries behave exactly as they do today

- given: a note not showing its checkboxes
  when:  the editor is open
  then:  no menu is drawn anywhere

- given: the checkbox mode is switched on from the add sheet
  when:  the boxes appear
  then:  the menu appears in the same frame, at the title

- given: a note with a title, and the caret in it
  when:  the clear button is tapped
  then:  the title is empty, the note records the edit the way a typed
         change does, and the caret is still in the title

- given: a note with a title
  when:  the caret is not in the title, or the title is empty
  then:  no clear button is drawn

- given: a title long enough to wrap to three lines, with the caret in it
  when:  it is drawn with the checkbox mode on
  then:  the menu stands on the first line box and the clear button on the
         last, and neither covers the other

- given: a one-line title with the caret in it
  when:  the checkbox mode is switched on and then off again
  then:  the clear button steps in beside the menu and back out to the
         field's right edge, in the frame the menu appears and leaves in,
         and at no point do the two overlap

- given: a note in the trash, or one sync has frozen
  when:  either control is tapped
  then:  it refuses, and says why, the way the app bar's menu does today

- given: any of the eleven note colours, in either brightness
  when:  the menu's glyph is drawn on it
  then:  it clears 4.5:1 against the note, the way the note's own text does
```

- Widget tests drive both controls through the real header: the menu's
  presence follows the document's mode, the clear button's follows the
  title's focus and its text, and clearing empties the field and reports the
  edit.
- `frontend/doc/architecture/editor-screen.md` and `ChecklistMenu`'s doc
  comment stop saying the menu lives in the app bar.
- `fvm flutter analyze` clean and `fvm flutter test` green.

# Evidence

- User report and decision, 2026-08-25, from screenshots of Google Keep:
  the menu at the title's top-right, the clear button at the end of the
  title's last line, and the `j` that runs under it
- Maintainer's decisions, 2026-09-08: the right-edge anchor over a measured
  one, focus-gated visibility, no undo, a bare menu and a pilled clear
  button, and that `F067`'s line `X` is a different control and stays
  differently drawn
- `frontend/lib/notes/presentation/note_editor/widgets/checklist_menu.dart`
  — the control as it stands, its document listener, and the doc comment
  that says the app bar is where Keep puts it
- `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart` —
  `_Header`'s `TextField`, and the `actions:` list the menu is removed from
- `frontend/doc/architecture/editor-screen.md` — the account of what the
  app bar carries
- `B027` — the task that stated the title's spacing and its line box and
  took the `InputDecoration` off the field this one puts controls on
- `B025` — the task that gave every control's fill the note's colour, and
  gave `ChecklistMenu` the `noteColour` this one leaves it with no use for
