# Give the core the note document and its editor

# Abstract

A note is a CRDT document of our own; the core owns the model, every
editing operation, undo and the format.

# Context

ADR-0039 replaces AppFlowy's document with a model this project defines
and makes the core the editor's backend:

```yaml
note:
  title:       plain text CRDT, one line; marks refused, a pasted newline becomes a space
  meta:        last-writer-wins registers: pinned, archived, colour, rank, trashed_at, created_at
  labels:      add-wins set of label ids
  attachments: add-wins set of blob references (ADR-0034's list, as a set)
  blocks:      movable list of block, each with a stable id
block:
  kind:    paragraph | heading1 | heading2 | list_item | check_item
  indent:  0 | 1                    # list kinds only
  checked: bool                     # check_item only
  text:    rich text with marks {bold, italic, underline}
```

The editor backend reaches the document through one `Document` trait, so
the crate is swappable. Loro is the first implementation; yrs the fallback
if the spike below fails. Operations: insert and delete text, split and
merge blocks, toggle a mark, change a kind, indent and outdent, tick and
untick (with the sink as a move), move a block, and the rule that a
backspace right after an automatic list marker undoes the marker. Undo is
the CRDT's local undo, per session.

The range and the behaviours are what the Dart client built and documented
in `frontend/doc/architecture/editor.md` and `editor-screen.md`; those two
pages are the specification of the operations until this task replaces
them.

Search (FTS5 over the plaintext) belongs to the core and reads this model;
whether it lands here or in F099 is a preparation call.

## Open questions

- **The gate before ADR-0039 counts as passed**: a measured Loro state
  size, encoded, for a note at Keep's character limit after a realistic
  edit history, in wasm, against ADR-0035's account bound.
- Checkpoint and delta export are Loro's; the shape F098 needs from this
  crate (export since version vector, import, shallow snapshot at a
  frontier) is fixed here.
- The format generation under ADR-0026 that carries the new encoding, and
  what an older reader does with it (there is none shipped; the ladder
  still has to say).
- Whether `rank` stays a register or the notes list's order moves into a
  movable list of its own later (out of scope here; ADR-0015 stands).

# Goal

A core crate in which a note is a CRDT document with the model above,
every editing operation Keep's editor needs is a function on it, undo is
local, and the document exports and imports the deltas and checkpoints
F098 will carry.

# Acceptance Criteria

- Every operation the two editor pages describe exists on the trait and is
  tested against the behaviour those pages state, including the backspace
  rule and the sink of a ticked item.
- Two documents edited concurrently converge under every row of the table
  in the 2026-09-16 design note, including a reorder on both sides.
- Local undo reverts this device's last operation and leaves a remote edit
  in between intact.
- The state-size measurement is written into ADR-0039's detail directory
  and the record's `built` or its r5 is revised accordingly.
- `frontend/doc/architecture/editor.md` is replaced by the core's page for
  the document, and ADR-0039 moves from `none`.

# Evidence

- ADR-0039; ADR-0007 and ADR-0006 as superseded, for what the view had to
  do without a seam
- `doc/design-notes/2026-09-16-one-core-thin-shells.md`, forks 3 and 4
- `doc/design-notes/2026-09-07-crdt-assessment.md`, the data model sketch
  and the block-identity finding
- `frontend/doc/architecture/editor.md`, `editor-screen.md`: the operations
