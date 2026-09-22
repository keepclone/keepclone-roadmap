# Redraw the open editor while the keyboard is composing: a remote edit, an indent

# Abstract

The open editor re-reads the note only when no field is composing, and
SwiftKey keeps the last word composing until the caret moves — so the
hold never ends on its own. Everything a re-read would draw that is not
the composing field's own text waits for a caret move or a reopen: an
edit made on a second device, and a checklist row's new level after an
indent, are the two seen so far. From the user's side the editor looks
stale, then jumps.

**Absorbed `B074` on 2026-09-23** (the maintainer: "fold the two bugs
into one task only"). `B074` was the indent seen on its own; it is the
same hold, so its repro, hypothesis and criteria are here.

# Context

Both seen by the maintainer on 2026-09-23, build `d9e5509`, a Galaxy S23
(Android 16, SwiftKey).

**A remote edit.** The emulator and the phone with the same plain-text
note of four lines open. The emulator shows the phone's changes within
seconds; the phone shows the emulator's only after its caret is moved.

**An indent.** The maintainer's repro, verbatim:

> Create new note => add checkboxes => add two lines, indent the 2nd =>
> UI does not render the line indented but closing the note reveals
> that the line has been indented (the preview renders it correctly)
> and re-opening the note also renders it correctly and from then on
> the editor UI renders the indentation also correctly when changing it.

The core has taken the `Indent` — the card's preview and the reopened
note show the row nested. Keep draws an indent the moment the row is
dragged sideways.

**Confirmed on the phone, 2026-09-23:** with the second row indented
and not drawn so, moving the caret to the first row makes the second
row draw indented at once. Moving the caret is what ends SwiftKey's
composition, so the held re-read runs the moment no row composes — the
mechanism below, seen from the outside.

**The mechanism** — read from the code at `d9e5509`, not instrumented:

```yaml
the hold:
  mobile/lib/notes/editor/open_note_editor.dart:
    _reconcileWhenReady (:446) returns while _anyComposing (:456) -
    the body's, the title's or any row's composing range is valid
    (checklist_fields.dart:96, rows.anyComposing) - and runs at the
    first moment none is
    (:482) a reconcile already reading re-asks and returns if a
    region opened meanwhile
    _note is assigned only in _show (:545) and refresh (:1125), so
    nothing redraws while the hold stands
SwiftKey:
  keeps a composition open on the last word typed until the caret
  moves, so after the user stops typing the range stays valid
  indefinitely
reached by a remote edit:
  a remote NoteChanged asks for a reconcile, which is held
reached by an indent:
  open_note_editor.dart:897 (_checklist) sends one core operation
  through _operation (:1142), whose reply carries no rows; then
  _wants(automatic) and _reconcileWhenReady - F114's "read back
  after" - which is held
  note_checklist_body.dart:113 draws nested from row.parent on
  _editor.note, so the level is whatever Note the editor last stored
  the row handle takes no focus, so the region stays valid through
  the gesture
why a fresh note and not a reopened one:
  in the fresh note the second row was just typed and still composes;
  a reopened note's rows are written from the core with no region, so
  a drag with no typing between finds nothing composing. "New note" is
  probably incidental: a reopened note should show it too once a row
  is typed into and then indented - the first thing to confirm
not the cause, checked:
  justCreated (open_note_editor.dart:82) changes only the discard on
  leave and the first focus (note_editor_screen.dart:84), nothing in
  the drawing path; no generation guard drops the first answer - the
  reconcile never starts
```

The hold is not a mistake to delete. `mobile/doc/architecture/editor.md`
carries F113's reasons under "Nothing is written into the field while a
composition is open" (`:96`; a changed composing region restarts the
IME, which throws the word being composed away; so `.text =` is never
assigned and the reconcile waits) and "A late answer may not rewind the
field". F114 took the same rule per row ("Composition holds every row",
`:517`, its V10). The hold assumed a composition is short; with
SwiftKey it is not. And it guards writing a field's *text*: an indent
changes no text, only the `parent` the body draws from, so it is held
without needing to be.

Open questions:

- A remote change: apply it around the composing word — keep the
  region's text and its offsets shifted by what landed before it — so
  the IME sees no composing change; or end the composition safely
  (commit it the way a caret move does) and then write; or both, by
  where the remote change falls.
- Whether a remote change that touches the composing word itself is
  held, merged, or ends the composition.
- An indent: draw the answer's levels without writing any field while
  a region is open — take the `Note` into `_note` and repaint, as
  `refresh()` does for marks — and leave the text write-back to the
  held reconcile; or end the composition on a checklist gesture, as a
  caret move would; or share whatever the remote edit ends up doing.
- Whether `_note` taken early can disagree with `_shown` while the
  hold stands (a row's line number read from one, its text from the
  other), and what the handle then names.
- Whether a `Drag` (a row moved up or down) and a tick show the same
  delay; they go through the same `_checklist` path and are drawn from
  the same `_note`.
- Whether Gboard behaves the same; the fix must not depend on one
  keyboard's habit.

# Goal

While the user has stopped typing but the keyboard still holds a word,
the open editor draws what it re-reads at once — in the text body, the
title and every checklist row — without losing or restarting the word
being composed: a note edited on a second device appears within the
same seconds the other direction takes, and a checklist gesture
(indent, outdent, a sideways drag) draws its result, in a note made
this session as in one reopened.

# Acceptance Criteria

- With a composing range open and no keystroke, a remote `NoteChanged`
  reaches the field without the caret being moved.
- After `Indent` or `Outdent` — from the handle's action or a sideways
  drag — in a note created in this session, the row draws at its new
  level at once, without the caret moving and without the note being
  closed.
- The composing word is not overwritten and the IME is not restarted:
  F113's two traps still hold, no field's text or composing range is
  written while a region is open, and `grep -rn "\.text = "
  mobile/lib/notes` still answers 0.
- The same holds per row in checklist mode (F114's V10): a remote change
  to one row lands while another row composes.
- Widget tests drive a field with a valid composing range, deliver a
  remote change before, inside and after the region, and assert the
  text, the composing range and the selection that result.
- A widget test pins the indent: the note is created through the same
  path the plus uses (`createNote`, then
  `NoteEditorScreen(justCreated: true)`), checkboxes shown, two rows
  typed, the second left with a valid composing range; `Indent` sent;
  the row is drawn nested in the next frame and the composing range is
  unchanged. The same with `Outdent` and with a sideways drop.
- By hand on the Galaxy S23 with SwiftKey: against the emulator, the
  phone shows the emulator's edits within seconds without a caret move;
  and the maintainer's indent repro draws the indent at once.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- The maintainer's by-hand checks, 2026-09-23, build `d9e5509`, Galaxy
  S23 / Android 16 / SwiftKey — the remote edit against the emulator,
  the indent quoted above, and the caret move that draws it
- `F100`'s acceptance criterion: "a note edited on a second device
  appears in the phone's open editor without closing it" — this blocks it
- `mobile/lib/notes/editor/open_note_editor.dart:442-456` — the hold;
  `:897` — the checklist read-back
- `mobile/lib/notes/editor/note_checklist_body.dart:113` — the level
  drawn from `_editor.note`
- `mobile/doc/architecture/editor.md:96` and `:517` — F113's traps and
  F114's "Composition holds every row"
- `B074` — the indent as first filed, deprecated into this task
