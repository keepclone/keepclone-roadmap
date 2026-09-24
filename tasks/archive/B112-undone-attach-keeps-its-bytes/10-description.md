# Keep an undone attach from losing a picture's only bytes

# Abstract

Attaching a picture is an undo step. Undo takes the entry off the note
and does nothing else: no blob delete is queued. ADR-0014 §5 counts "a
local write drops an entry" as one of the two acts that delete a blob,
and the undo is such a write, yet nothing treats it as one. What
follows depends on whether the bytes were uploaded yet:

```yaml
pending (sealed here, not yet uploaded):
  the next transfer pass runs free_unnamed; no note names the address
  and no delete is owed for it, so the row and its bytes are forgotten.
  They were the only copy. A Redo then names an address with no bytes
  on this device or on the account: a grey box on every device, for
  good.
confirmed (uploaded):
  the local copy is freed, which is fine, but the account keeps the
  bytes and nothing will ever delete them: the orphan ADR-0014 says
  only a bug can leave behind, counted against the account's storage
  (ADR-0035).
```

# Context

```yaml
core, at d04fe2b:
  keepclone-sync/src/blobs.rs:
    free_unnamed (380-394): forgets every row that no note names,
      except a Pending row with an owed delete ("or there was never
      one to send, because no note ever named the address")
    queue_delete (320): the owed delete; idempotent
    addresses_notes_name (398-412): reads the stored note records,
      i.e. what the open session last sealed
  keepclone-sync/src/transfer.rs:151-157: the pass frees first, then
    uploads what the notes name (upload_owed(&named)) - an unnamed
    pending row is never uploaded
  keepclone-document/src/session.rs:476-481: add_attachment goes
    through run, one ordinary commit, so one undo step
  keepclone-document/src/session.rs:538-550: Session::undo / redo -
    document undo, keep_ticked_items_whole; nothing about blobs
  keepclone-core/src/account/notes.rs:351-376: edit_note(Undo|Redo)
    stores the rewind with engine.write_note; no blob bookkeeping
  keepclone-core/src/account/attachments.rs:84-141: attach_picture
    writes via engine.write_note_with_blob; remove_attachment via
    write_note_removing_blob, which queues the delete
```

`B101` (done) took a picture's *removal* out of undo and leaves
blobs.rs and the attach's undo step untouched on purpose (its
Boundaries and Risks name this finding). Its execution measured Loro
1.16's undo transform: after a removal outside undo, the attach's undo
writes the removal again and answers changed: a dead press, and the
next press takes the step below. So after `B101`, the path left is the
one described here — Undo straight after an attach, with no delete in
between. This task depends on `B101` because the shapes below are
judged against the undo behaviour it landed.

## Decision: adding a picture is not an undo step

The maintainer decided on 2026-09-24: attaching a picture is committed
outside undo, as `B101` made its removal. Undo never takes a picture
off; the person who added one by mistake deletes it by hand from the
viewer, whose Delete asks first and queues the blob's delete
(ADR-0014 §5). This was shape A of the three weighed in preparation:

```yaml
A_attach_outside_undo:   chosen
  why: no path drops an entry without the delete ADR-0014 §5 asks for,
       and the attach and the removal follow one rule
  cost: an accidental attach is not undone by Undo
B_undo_is_a_delete:      not taken - blob bookkeeping on the undo path,
                         and the attach's Redo silently does nothing
C_keep_while_redoable:   not taken - the sync crate's free would have
                         to learn what open sessions could name, and a
                         process dying before close leaves the orphan
```

`B101` (landed, 6016cf2) is the shape to follow:
`Session::remove_attachment` ends the typing step, commits pending
writes as the person's, takes the entry off uncommitted and commits
with `commit_outside_undo`. `Session::add_attachment` today goes
through `run`, which makes it a step. With the attach outside undo
too, `B101`'s follow-up disappears on the way: the dead Undo press
over a spent attach step (`B101`'s `50-result.md`) needs an attach
step on the stack, and there is none.

# Goal

Adding a picture is no undo step: no undo or redo takes a picture off
a note or puts one back, so none leaves a note naming an address whose
bytes are gone, or leaves bytes on the account with no delete owed.

# Acceptance Criteria

- The attach is committed outside undo, in the shape of `B101`'s
  removal: the typing step before it ends and stays the next Undo, a
  pending write before it stays a step of its own, and the attach
  itself adds none.
- Core test: type, attach a picture, Undo: the picture stays on the
  note and the typing is taken back; Redo does not take the picture
  off. Seen red on today's code.
- Core test: attach a picture, Undo, run a transfer pass: the pending
  blob's row and bytes are still there and are uploaded (an undo never
  frees them). Seen red on today's code.
- Core test: type, attach, delete the picture from the viewer, then
  Undo: the first press takes the typing (no dead press, which
  `B101` recorded as its follow-up). `B101`'s test that pinned the
  dead press (`undo_after_a_picture_delete_never_brings_it_back_and_
  reaches_the_typing`) flips to this; seen red on today's code.
- Every other `B101` test stays green, unchanged.
- `core/doc/architecture/document.md` (the rule list, the operation
  table's attach row, the trap "A write the session makes on its own
  has to be kept out of undo"), `application-api.md` ("attach is an
  Operation and remove is too") and `attachments.md` say that neither
  adding nor removing a picture is an undo step, and why; ADR-0014 §5
  holds as written.
- The core gate in `CLAUDE.md` is clean.

# Evidence

- `B101`'s `50-result.md` (the shape, and the dead Undo press) and
  its `30-plan.md`, Risks: "an Undo of an attach takes the entry
  off without queuing a delete; a transfer pass then forgets a
  still-pending blob's only bytes (`free_unnamed`, 'no note ever named
  the address'), and a Redo names an address with no bytes anywhere."
- `core/crates/keepclone-sync/src/blobs.rs` `free_unnamed`,
  `queue_delete`, `addresses_notes_name`
- `core/crates/keepclone-sync/src/transfer.rs` `transfer_steps`
- ADR-0014 §5 ("Deleting is explicit") and its consequence "Nothing
  finds an orphan"
- The maintainer's decision of 2026-09-24: adding a picture is not an
  undo step; a wrong one is deleted by hand
- `core/crates/keepclone-document/src/session.rs` `add_attachment`
  (through `run`) and `remove_attachment` (`commit_outside_undo`)
- The old client never made an attach an undo step: its pictures came
  from the note service's attachment watch, outside the editor's undo
  manager (`frontend/lib/notes/domain/editor_session.dart`, `canUndo`
  and `attachImage`)
