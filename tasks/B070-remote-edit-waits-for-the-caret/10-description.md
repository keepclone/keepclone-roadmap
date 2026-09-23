# Redraw the open editor while the keyboard is composing: a remote edit, an indent

# Abstract

The open editor re-reads the note only when no field is composing, and
SwiftKey keeps the last word composing until the caret moves — so the
hold never ends on its own. Everything a re-read would draw waits for a
caret move or a reopen: an edit made on a second device, and a checklist
row's new level after an indent, are the two seen so far. From the
user's side the editor looks stale, then jumps.

The fix replaces the hold with the platform's own rule: a write may
change the text around an open composing region as long as the region's
characters still stand, shifted by what landed before them. Only a write
that rewrites the composed word itself, or moves its row to another line,
clears the region, and that restart is the accepted cost.

**Absorbed `B074` on 2026-09-23** (the maintainer: "fold the two bugs
into one task only"). `B074` was the indent seen on its own; it is the
same hold.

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

**Confirmed on the phone:** with the second row indented and not drawn
so, moving the caret to the first row draws it indented at once. A caret
move is what ends SwiftKey's composition.

**The hold, at `d9e5509`:**

```yaml
mobile/lib/notes/editor/open_note_editor.dart:
  :442-450  _reconcileWhenReady returns while _anyComposing (:446)
  :456-457  _anyComposing: the body's, the title's or any row's
            composing range is valid (checklist_fields.dart:236)
  :482-485  a reconcile already reading re-asks and returns if a region
            opened meanwhile
  :545      _note is assigned in _show (and refresh, :1125) only, so
            nothing redraws while the hold stands
  :897-905  _checklist (indent, outdent, drag, tick): one operation,
            then _wants(automatic) and the held reconcile
mobile/lib/notes/editor/note_checklist_body.dart:113:
  nested: row.parent != null, read off _editor.note
mobile/lib/notes/editor/note_body_controller.dart:60-76:
  writeValue always writes composing: TextRange.empty (:71)
open_note_editor.dart:660-671:
  _writeTitle the same, and its caret at the title's end
```

A fresh note shows the indent symptom because its second row was just
typed and still composes; a reopened note's rows are written from the
core with no region. It is the composition, not `justCreated`.

**What the platform allows** (pinned SDK 3.41.9, `engine/src/flutter/
shell/platform/android/io/flutter/plugin/editing/`):

```yaml
TextInputPlugin.java:488-501  composingChanged: the region's length
                              moved, or a character inside it did
TextInputPlugin.java:505-528  the IME is restarted if and only if a
                              region was open and composingChanged
ListenableEditingState.java:152-169  a framework write replaces the
                              text and sets the region where it says
InputConnectionAdaptor.java:564-579  the IME is told by updateSelection,
                              which Android skips when selection and
                              region did not move
no framework-side "finish composing": TextInputChannel carries no such
  method; the IME ends a composition, the framework can only clear it
```

So a change after the composed word reaches the keyboard as nothing at
all; a change before it reaches it as selection and region shifted
together; only a change to the word itself, or a region cleared, restarts
it. The restart loses the keyboard's state for the word (its suggestion,
a half-built syllable), not its characters: they are the field's value
and the core already holds them.

**Google Keep** takes another device's edit live in an open note. What
it does to an open composition under SwiftKey is not observed here; the
phone check observes it. It cannot move the rule, which is bounded by the
platform above: nothing can keep more of a composition than an untouched
region.

**The old client** (`frontend/`, AppFlowy) is a different mechanism:
edits are document transactions, not a `TextField` value, and it had no
composing hold. Neither `B070` nor `F113` records this symptom for it.
`F113`'s phone check 4 passed the hold because the composed word was
finished, which ends the composition; an idle one was never tried.

`mobile/doc/architecture/editor.md` carries the hold as F113's trap
"Nothing is written into the field while a composition is open" (`:96`)
and F114's "Composition holds every row" (`:517`). Both are rewritten by
this task to the rule above. F113's other rule stands:
`TextEditingController.text` is never assigned.

# Goal

While the keyboard holds a word open and the person has stopped typing,
the open editor draws what it re-reads at once, in the body, the title
and every checklist row. The composed word keeps composing whenever the
change left its characters alone. An edit from a second device appears
as fast as it does the other way; a checklist gesture (indent, outdent,
a sideways drop) draws its result in a note made this session as in one
reopened.

# Acceptance Criteria

- With a composing range open and no keystroke, a remote `NoteChanged`
  is drawn in the field without the caret moving. A change before the
  composed word shifts the range by what landed; a change after it
  leaves the range as it was; in both the range names the same
  characters.
- A remote change that rewrites the composed word itself is drawn as the
  core answers it, and the range is cleared. No character the field
  showed is lost.
- The same per row in checklist mode: a remote change to one row lands
  while another row composes, and the composing row's range is
  unchanged. The title follows the same rule.
- After `Indent` or `Outdent` (from the handle's action or a sideways
  drop) in a note created in this session, with the row still
  composing, the row draws at its new level in the next frames and its
  composing range is unchanged.
- No state pushed to the platform while a region is open changes the
  region's length or characters (the engine's `composingChanged`),
  except in the rewritten-word case above and a row moved to another
  line.
- `grep -rn "\.text = " mobile/lib/notes` still answers 0.
- `mobile/doc/architecture/editor.md` states the new rule in place of
  the hold, with its trap blocks.
- By hand on the Galaxy S23 with SwiftKey, against the emulator: the
  phone shows the emulator's edits within seconds without a caret move,
  and the maintainer's indent repro draws the indent at once.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- The maintainer's by-hand checks, 2026-09-23, build `d9e5509`, Galaxy
  S23 / Android 16 / SwiftKey: the remote edit against the emulator, the
  indent quoted above, and the caret move that draws it
- `F100`'s criterion: "a note edited on a second device appears in the
  phone's open editor without closing it". This blocks it, through `F117`
- `mobile/lib/notes/editor/open_note_editor.dart:442-457, :482-485` (the
  hold), `:897-905` (the checklist read-back)
- the pinned engine's `TextInputPlugin.java:488-528` (when the IME
  restarts)
- `F113`'s D2 (option B, the hold) and phone check 4; `F114`'s V10
- `B074`: the indent as first filed, deprecated into this task
