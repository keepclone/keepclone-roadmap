# Undo can put a purged label's id back onto a note

# Abstract

The person takes a label off an open note, then the label is purged,
here or on another device. Undoing that step re-inserts the purged id.
The fix: after every undo and redo, the account strips from the open
note the ids that end at a purge, as a write outside undo.

# Context

```yaml
core/crates/keepclone-document/src/session.rs:
  remove_labels     the removal: one undo group of the person's own
  strip_labels      B080: a purge's ids off an open note, outside undo
  undo / redo       Loro's UndoManager, then the untick repair
core/crates/keepclone-core/src/account/notes.rs:
  edit_note         runs Undo / Redo on the session, writes the record
core/crates/keepclone-core/src/account/labels.rs:
  purge_label       strips every note carrying the label (ADR-0018)
```

Reproduced on paper against ccc4f46:

```text
open note, labels {L/t}          (an add-wins set: key "<id>/<tag>")
RemoveLabel L -> remove_labels   step S1 = delete "L/t"; record written
PurgeLabel L  -> strip_labels    the note carries no L: writes nothing
Undo          -> Loro undoes S1  "L/t" inserted again; edit_note writes
                                 the record; the next pass pushes it
read          -> names_of, the label filter: resolve_label(L) is None,
                 so no chip and no filter hit; the id is on the wire
```

A pulled purge does the same: the purging device's strip deletes
nothing, or the same key, and this device's undo inserts it again.
Keep has no analogue: a deleted label never comes back onto a note.

Found preparing `B080` (plan, Risks); this lands on the stack B080
left.

Decided (defaults, open to veto in the plan):

- After an undo or redo, the account strips from the open note every
  id whose entry, or alias chain, ends at `purged`, through
  `Session::strip_labels`, in the same write as the undo.
- An id this device cannot resolve for any other reason stays: it may
  be a label another device made that this one has not pulled.
- An undo whose step held only purged ids is spent and shows nothing;
  it is not skipped over to the step below.

Rejected: skipping or emptying the step itself (Loro's UndoManager can
neither drop one step nor filter what it restores); leaving it (the
stray id syncs to every device forever, against ADR-0018's strip).

# Goal

No undo or redo brings a purged label's id back onto a note.

# Acceptance Criteria

- Through `Command`; the first three red on ccc4f46, the last three
  guards, each seen red under the mutation the plan names:
  - `RemoveLabel` on an open note, a local purge, `Undo`: the note
    carries none of the label's ids, stored and read back.
  - the same with the purge pulled from another device.
  - a `Redo` after that leaves none either.
  - a title edit made before the removal is the very next undo after
    it, and that undo brings no id back either.
  - a live label's removal still undoes and puts the label back.
  - an id the labels record does not know survives an undo.
- `document.md`'s own-write trap says what undo does across a purge,
  and why the strip is keyed on `purged`, not on "resolves to nothing".
- `cargo fmt --check`, clippy `-D warnings`, `cargo test` clean.

# Evidence

`B080`'s plan, Risks; `ADR-0018` "Deleting a label" (the id is
stripped from every note carrying it); `ADR-0039` r9 (undo is the
person's own steps); `core/doc/architecture/document.md`, "A write the
session makes on its own has to be kept out of undo".
