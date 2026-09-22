# Draw an indented row at its new level while the keyboard is composing

# Abstract

In a checklist that was just typed into, indenting a row leaves it
drawn flat. The core has taken the `Indent` — the card's preview shows
the row nested, and so does the note once reopened — but the open
editor does not redraw the row's level until something ends the
keyboard's composition.

**Deprecated on 2026-09-23; absorbed by `B070`.** The indent is held by
the same re-read that holds a remote edit — the editor re-reads the
note only when no row composes, and SwiftKey keeps the last word
composing until the caret moves — so the maintainer folded the two into
one task. `B070` carries this repro, the hypothesis and the criteria.

# Context

The maintainer's repro, 2026-09-23, build `d9e5509`, Galaxy S23,
Android 16, SwiftKey, verbatim:

> Create new note => add checkboxes => add two lines, indent the 2nd =>
> UI does not render the line indented but closing the note reveals
> that the line has been indented (the preview renders it correctly)
> and re-opening the note also renders it correctly and from then on
> the editor UI renders the indentation also correctly when changing it.

Keep draws an indent the moment the row is dragged sideways.

**Hypothesis** — read from the code at `d9e5509`, not reproduced:

```yaml
where the level is drawn:
  mobile/lib/notes/editor/note_checklist_body.dart:113:
    nested: row.parent != null — row from _editor.note.uncheckedRows,
    so the level is whatever Note the editor last stored
what Indent does:
  mobile/lib/notes/editor/open_note_editor.dart:897 (_checklist):
    one core operation through _operation (:1142), whose reply carries
    no rows; then _wants(automatic) and _reconcileWhenReady — the
    "read back after" of F114's plan
the hold:
  open_note_editor.dart:446: _reconcileWhenReady returns while
    _anyComposing (:456) — body, title, or any row
    (checklist_fields.dart:96, rows.anyComposing)
  open_note_editor.dart:482: a reconcile already reading re-asks and
    returns if a region opened meanwhile
  _note is assigned only in _show (:545) and refresh (:1125), so
  nothing redraws the levels while the hold stands
why a fresh note and not a reopened one:
  in the fresh note the person has just typed the second row, and
  SwiftKey keeps the last word composing until the caret moves (the
  same habit B070 found). The row handle takes no focus, so the region
  stays valid through the gesture and the reconcile never runs. A
  reopened note's rows are written from the core with no region; a
  sideways drag with no typing between finds nothing composing and the
  read-back draws at once. Closing ends the composition, so the
  preview and the reopened note show the core's truth.
not the cause, checked:
  justCreated (open_note_editor.dart:82) changes only the discard on
  leave and the first focus (note_editor_screen.dart:84), nothing in
  the drawing path; no generation guard drops the first answer — the
  reconcile never starts
```

So "new note" is probably incidental: any row with a live composing
region should show it — including a reopened note once a row is typed
into and then indented. That is the first thing to confirm.

The hold is F113's trap ("Nothing is written into the field while a
composition is open", `mobile/doc/architecture/editor.md:96`) taken per
row by F114 ("Composition holds every row", `editor.md:517`). It guards
writing a field's *text*. An indent changes no text — only the `parent`
the body draws from — so it is held without needing to be.

Related: B070 is the same hold seen from a remote edit. The two may
share a fix, or not: B070 has to land text; this one does not.

Open questions:

- Draw the answer's levels without writing any field while a region is
  open — take the `Note` into `_note` and repaint, as `refresh()` does
  for marks — and leave the text write-back to the held reconcile; or
  end the composition on a checklist gesture, as a caret move would.
- Whether a `Drag` (a row moved up or down) and a tick show the same
  delay; they go through the same `_checklist` path and are drawn from
  the same `_note`.
- Whether `_note` taken early can disagree with `_shown` while the
  hold stands (a row's line number read from one, its text from the
  other), and what the handle then names.

# Goal

A checklist gesture — indent, outdent, a sideways drag — draws its
result at once, whether or not the keyboard is still composing a word
in some row, in a note made this session as in one reopened.

# Acceptance Criteria

- After `Indent` or `Outdent` — from the handle's action or a sideways
  drag — in a note created in this session, the row draws at its new
  level at once, without the caret moving and without the note being
  closed.
- A widget test pins it: the note is created through the same path the
  plus uses (`createNote`, then `NoteEditorScreen(justCreated: true)`),
  checkboxes shown, two rows typed, the second row left with a valid
  composing range; `Indent` sent; the row is drawn nested in the next
  frame, and the composing range is unchanged.
- The same with `Outdent` and with a sideways drop.
- F113's and F114's traps still hold: no field's text or composing
  range is written while a region is open, and
  `grep -rn "\.text = " mobile/lib/notes` still answers 0.
- By hand on the Galaxy S23 with SwiftKey: the maintainer's repro draws
  the indent at once.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- The maintainer's by-hand check, 2026-09-23, build `d9e5509`, Galaxy
  S23 / Android 16 / SwiftKey — quoted above
- `mobile/lib/notes/editor/open_note_editor.dart:442-456` — the hold;
  `:897` — the checklist read-back
- `mobile/lib/notes/editor/note_checklist_body.dart:113` — the level
  drawn from `_editor.note`
- `mobile/doc/architecture/editor.md:96` and `:517` — the traps the
  hold carries
- B070 — the same hold, reached by a remote edit

**Confirmed on the phone, 2026-09-23 (the maintainer):** with the second
row indented and not drawn so, moving the caret to the first row makes
the second row draw indented at once. Moving the caret is what ends
SwiftKey's composition, so the held re-read runs the moment no row
composes — the mechanism above, seen from the outside.
