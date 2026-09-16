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
  labels:      set of label ids
  attachments: set of blob references (ADR-0034's list, as a set)
  blocks:      movable list of block, each with a stable id
block:
  kind:    paragraph | heading1 | heading2 | list_item | check_item
  indent:  0 | 1                    # list kinds only
  checked: bool                     # check_item only
  text:    rich text with marks {bold, italic, underline}
```

The editor backend reaches the document through one `Document` trait, so
the crate is swappable. Loro is the first implementation; yrs the fallback
if the state-size gate fails. Operations: insert and delete text, split
and merge blocks, toggle a mark, change a kind, indent and outdent, tick
and untick (with the sink as a move), move a block, and the rule that a
backspace right after an automatic list marker undoes the marker. Undo is
the CRDT's local undo, per session.

The range and the behaviours are what the Dart client built and documented
in `frontend/doc/architecture/editor.md` and `editor-screen.md`. Those two
pages are the specification of the operations where they agree with
ADR-0039's model; where they do not (a bullet is a `list_item` block, not
text on the line; a checklist is a block kind, not a mode over paragraphs)
the model wins, and `core/doc/architecture/document.md` becomes the
specification when this task lands.

Search over the plaintext is not this task. It reads this model and needs
an index the shells query, so it belongs to F099 or to a task of its own;
this crate exposes the plaintext of a note and nothing more.

## Decisions taken in preparation

The maintainer was not available; the 2026-09-16 design session settled
the shape, and preparation settled what it left open. Each item below is
recorded in `30-plan.md` with its reasoning. The ones marked *veto* are
product or model calls the maintainer may reverse when running
`roady task ready`; the others follow from the records.

```yaml
crate:          core/crates/keepclone-document; loro 1.x pinned; yrs only after
                a failed gate, logged and escalated, never chosen silently
sync_surface:   version() -> bytes, export_delta(since) -> bytes,
                export_checkpoint() -> bytes, import(bytes),
                from_checkpoint(bytes); the crate knows nothing of the
                wire or the envelope (F098)
format:         payload generation 2 is reserved for the CRDT note; it is the
                floor for note payloads (min_read = min_write = 2); no older
                reader exists, so no downgrade path is decided; the constant
                lands with F098, this task writes it down                 # veto
sets:           labels and attachments are add-wins, as ADR-0039 says: an
                observed-remove set encoded over one Loro Map each, one key
                "<id>/<tag>" per add with a fresh tag, membership = any key
                with the id's prefix, remove = delete every observed key;
                Loro's per-key LWW never fires because no two sides write
                the same key; the encoding is the executor's
markers:        "* " and "- " at the start of a paragraph make it a list_item;
                "1. " stays text and its return continues the numbering as
                the Dart tree did                                         # veto
checkboxes:     the mode is derived (every block is a check_item); showing it
                converts every block, hiding it converts back and drops
                ticks and indents; a heading loses its level under it     # veto
sink:           a ticked item and its nested run move to the head of the
                checked run; an unticked one moves to the end of the
                unticked run; no per-block rank register                  # veto
deleted_block:  a block deleted on one device while edited on another is
                gone, edit included; the movable list's rule, accepted    # veto
updated_at:     derived from the document's newest change timestamp, not a
                register
gate:           checkpoint of a 20,000-character note after a realistic
                history at most four times its UTF-8 plaintext; a keystroke
                delta within ADR-0041's 512-byte floor; measured natively # veto
search:         out of scope here, see above
rank:           stays a register; ADR-0015 stands; the notes list's order is
                not this task's
```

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
- `frontend/doc/architecture/editor.md` points at the core's page for the
  document as its successor, `core/doc/architecture/document.md` is the
  specification of the operations, and ADR-0039 moves from `none`.

# Evidence

- ADR-0039; ADR-0007 and ADR-0006 as superseded, for what the view had to
  do without a seam
- ADR-0040, for the shape F098 needs from this crate; ADR-0026 and
  `doc/architecture/versioning.md`, for the generation
- `doc/design-notes/2026-09-16-one-core-thin-shells.md`, forks 3 and 4
- `doc/design-notes/2026-09-07-crdt-assessment.md`, the data model sketch
  and the block-identity finding
- `frontend/doc/architecture/editor.md`, `editor-screen.md`: the operations
- Loro 1.16.0 on docs.rs, checked 2026-09-16: `ExportMode`, `UndoManager`
  ("local-only"), `LoroMap` ("LWW"), and `movable_list_state.rs` for the
  position rule under a concurrent move
