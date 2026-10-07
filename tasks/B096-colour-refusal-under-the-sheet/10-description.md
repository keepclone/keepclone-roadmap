# Say a refused colour change where the person can see it

# Abstract

The colour sheet applies each tap at once and stays open. When a colour
change is refused, for example because the note was deleted or trashed
on another device meanwhile, the message saying so is drawn under the
open sheet, so the person does not see why the colour did not take.

# Context

Found in `F129`'s preparation ("probably hidden under the modal
sheet"); checked in the code on 2026-09-23 at `cfd1ad4`, and again in
preparation at main `eeff67e3`, after `B139` and `B156`:

```yaml
mobile/lib/notes/colour/note_colour_sheet.dart:19-28:
  showModalBottomSheet; the sheet stays open and reports every tap
mobile/lib/notes/list/notes_list_screen.dart:
  552-561  _colourSelection runs each tap through _run(.., 'coloured')
  497-521  _run narrows the selection to the refused notes and says
           the refusal with _say; a core that threw is said the same way
  478-484  _say: a snackbar on the list's own Scaffold, under the sheet
  583-597  the label sheet's run says nothing for this reason: "a
           snackbar would be under it"
mobile/lib/notes/editor/note_editor_screen.dart:
  271-283  _followTheTrash: a trash pulled from another device says
           "This note was moved to Trash." on the editor's Scaffold and
           leaves every popup up - under the colour sheet
  825-831  _openColours: the same sheet over one note
```

**The list's half is unchanged by `B139` and `B156`.** Both changed
the editor only: a lock (`B156` adds the write the core will not
store) now closes every popup over the editor before it says its
sentence (`B139`), and a note gone for good already closed them. What
still speaks under a sheet:

```yaml
list, colour sheet open:   any refused or unanswered run - a selected
                           note trashed or deleted elsewhere before the
                           redraw pruned it, the account closed, a
                           storage fault, the core gone
editor, colour sheet open: a note trashed on another device. Its
                           sentence is under the sheet, and every later
                           swatch is refused NoteInTrash, answered by a
                           read that changes nothing: silent
```

Not seen on a device. The list's refusal is rare: the selection drops a
note as soon as the view does.

Decided in preparation, by default (open to veto, `30-plan.md`):

- On the list, a colour run that is refused, partly or wholly, or that
  the core does not answer, closes the colour sheet, then says its
  sentence as every other run does, with the refused notes still
  selected. This also settles `B057`'s second edge (the next swatch
  colouring only the refused notes): the sheet is gone by then.
- In the editor, a note trashed elsewhere closes the popups over the
  editor before "This note was moved to Trash." is said, as the lock
  does since `B139`. Folded in here: the same sheet, the same hidden
  sentence, a few lines beside `B139`'s.

Keep has no counterpart to compare: its local write does not fail.

# Goal

A person who taps a colour that is refused is told so while they can
see it.

# Acceptance Criteria

- On the list, with the colour sheet open, a refused or unanswered
  colour run closes the sheet and its sentence is on screen, not under
  the sheet; the refused notes stay selected.
- On the list, a colour every selected note takes leaves the sheet open,
  as now.
- In the editor, with the colour sheet open, a trash from another device
  closes the sheet, "This note was moved to Trash." is on screen, not
  under it, and no `SetColour` is sent after it.
- `mobile/doc/architecture/notes-list.md`, `editor.md` and the sheet's
  own comment say when the sheet closes.
- Widget tests for each, red first; `fvm dart format .`,
  `fvm flutter analyze`, `fvm flutter test` and `cairn arch check` are
  clean.

# Evidence

- `F129`'s preparation finding (the lead's note of 2026-09-23)
- The lines above at `eeff67e3`
- `B139`'s description: "B096 is the same 'snackbar under the sheet'
  problem for the list's colour sheet"
