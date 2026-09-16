# Give the core the note document and its editor

# Abstract

A note is a CRDT document of our own whose body is one text with
attributes per line; the core owns the model, every editing operation,
undo and the format.

# Context

ADR-0039 replaces AppFlowy's document with a model this project defines
and makes the core the editor's backend. As revised on 2026-09-16:

```yaml
note:
  title:       plain text CRDT, one line; marks refused, a pasted newline becomes a space
  meta:        last-writer-wins registers by Lamport clock then peer id: pinned,
               archived, colour, rank, trashed_at, created_at, show_checkboxes
  labels:      add-wins set of label ids
  attachments: add-wins set of blob references (ADR-0034's list, as a set)
  body:        one rich text; lines separated by \n; always ends in \n
body:
  character:   marks {bold, italic, underline}
  line:        attributes on the line's terminating \n, never expanding
    heading:   none | 1 | 2
    checked:   bool
    indent:    0 | 1
  markers:     "* ", "- ", "1. " are text, recognised after leading spaces
```

**This is the second pass.** The first built the model the record had
before: a movable list of blocks, each with its own text. After trying
it in a playground the maintainer changed the foundation, for three
reasons recorded in ADR-0039 (r11-r13) and in `40-log.md`: Keep merges
characters across lines, which one text does and the block model did
not (it lost a joined line's concurrent edits); one text is one native
editable, so selection, IME and spellcheck are the platform's; and the
block model's moves broke Loro's undo, where a tick that moves nothing
leaves only a drag to move. Much of the first pass survives and is named
in the plan.

The behaviours are those of `frontend/doc/architecture/editor-screen.md`
("A list marker is text on the line", "Checkboxes are a mode over the
note", "A ticked item sinks, and nests one level", "An item is taken
away by its own control", "A checklist line is dragged by its handle"),
read against the revised model: where they describe a sink, a rank or a
tree, the model wins.

Search over the plaintext is not this task; the crate exposes the
plaintext and nothing more. The wire is F098's.

## What the maintainer settled (2026-09-16)

```yaml
body:        one Loro Text; the title stays its own one-line Text
line_attrs:  heading, checked, indent, as marks on the line's \n that never
             expand, the body always ending in \n (Quill's convention);
             the fallback if a newline mark does not hold is named in the plan
join:        when two lines join, the surviving line keeps the first line's
             attributes; the maintainer's Keep experiment is a named test
markers:     text; recognised after typed leading spaces; return continues
             with the same leading spaces and the next marker; a backspace
             right after that automatic edit removes the marker only and
             keeps the line and its spaces; return on a line holding only
             spaces and a marker ends the list. The continued leading
             spaces are an assumption still to be checked on Keep
checkboxes:  show_checkboxes is a register, not derived; every hard line is
             one item, a soft-wrapped line belongs to its item
tick:        sets `checked`, moves nothing; the checked section is a view
             over the unchanged text order, so an untick restores the place;
             a checked line is not draggable; no ranks
drag:        an unchecked line is cut and reinserted with its attributes;
             the same line dragged on two offline devices may duplicate and
             a concurrent edit lands at the old place: accepted, documented
registers:   ordered by Loro's Lamport clock then peer id
gate:        ADR-0039's state-size gate (D9) stands; a note grown large is
             copied, a copy being a new document without history
undo:        ordinary typing is grouped into steps; an automatic marker
             edit is its own step
f098:        a checkpoint keeping history to the horizon is F098's
```

# Goal

A core crate in which a note's body is one CRDT text with per-line
attributes, every editing operation Keep's editor needs is a function on
it, undo is local and grouped, and the document exports and imports the
deltas and checkpoints F098 will carry.

# Acceptance Criteria

- Every operation in the plan's table exists and is tested against the
  behaviour `editor-screen.md` states, as revised by the settled points
  above: markers after leading spaces, the backspace after an automatic
  edit, a tick that keeps position, the checked section as a view, a
  drag as a cut and reinsert, the join rule.
- The maintainer's experiment passes as a named test: two devices
  starting from "line1\nline2\nline3", with the edits recorded in
  ADR-0039's `one-text.md`, converge on "Aliane1aBxb\nClicne3c" on both.
- Two documents converge when a tick meets a concurrent edit of that
  line, a drag meets a concurrent edit, and a join meets a concurrent
  edit, in both arrival orders.
- Local undo reverts this device's last step and leaves a remote edit in
  between intact; a run of typing is one step, and an automatic marker
  edit is a step of its own.
- The body holds no movable list and no block identity; a line's
  attributes survive a checkpoint round trip.
- The state size is re-measured on the one-text body and written into
  ADR-0039's `state-size.md`, with the gate's verdict.
- `core/doc/architecture/document.md` specifies the one-text model and
  its operations, and ADR-0039's `built` moves from `none`.

# Evidence

- ADR-0039 as revised 2026-09-16 (r11-r16) and its detail
  `one-text.md`; ADR-0040 for the sync surface; ADR-0026 and
  `doc/architecture/versioning.md` for the generation
- `40-log.md`: the first pass, its Loro facts, the undo fuzz, the
  maintainer's decision
- `frontend/doc/architecture/editor-screen.md`: the behaviours
- Loro 1.16.0, read in the pinned source on 2026-09-16:
  `LoroText::mark` over any non-empty range, with `ExpandType::None`
  among the per-key rules; `LoroText::get_cursor` for a character's
  stable id; `UndoManager::set_merge_interval` (ms, default 0),
  `group_start`/`group_end`, and an import touching a grouped container
  ending the group (`undo.rs`)
