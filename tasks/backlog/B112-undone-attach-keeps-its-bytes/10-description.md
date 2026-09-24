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
core, at 6718c10:
  keepclone-sync/src/blobs.rs:
    free_unnamed (379-394): forgets every row that no note names,
      except a Pending row with an owed delete ("or there was never
      one to send, because no note ever named the address")
    queue_delete (319-331): the owed delete; idempotent
    addresses_notes_name (397-412): reads the stored note records,
      i.e. what the open session last sealed
  keepclone-sync/src/transfer.rs:146: the pass frees first, then uploads
    what the notes name (upload_owed(&named)) - an unnamed pending row
    is never uploaded
  keepclone-document/src/session.rs:495-507: Session::undo / redo -
    document undo, keep_ticked_items_whole; nothing about blobs
  keepclone-core/src/application/editor.rs:197-216: undo/redo ->
    account.edit_note(NoteOperation::Undo|Redo); no blob bookkeeping
  keepclone-core/src/account/attachments.rs: attach_picture writes via
    engine.write_note_with_blob; remove_attachment via
    write_note_removing_blob, which queues the delete
```

`B101` (ready) takes a picture's *removal* out of undo and leaves
blobs.rs and the attach's undo step untouched on purpose (its
Boundaries and Risks name this finding). Its preparation read Loro
1.16's undo transform: after a removal outside undo, the attach's undo
writes nothing and is skipped. So after `B101`, the path left is the
one described here — Undo straight after an attach, with no delete in
between. This task depends on `B101` because the shapes below are
judged against the undo behaviour it lands.

## Open question: which shape fixes it

```yaml
A_attach_outside_undo:
  what:  attaching, like B101's removal, is committed outside undo;
         Undo never takes a picture off, the viewer's Delete (which
         asks, and queues the delete) is the way to remove one
  for:   no path drops an entry without the delete ADR-0014 §5 asks
         for; symmetric with B101; one session method
  cost:  an accidental attach is not undone by Undo; whether Keep's
         Undo takes back an added image is not verified here and
         should be checked on a device before choosing
B_undo_is_a_delete:
  what:  an undo or redo that drops an entry queues its delete, as
         any local write that drops one does; the attach's redo is
         then spent (a redo would name a deleted address, which the
         account refuses to take an upload to, r12)
  for:   ADR-0014 §5 read literally; undo still takes an attach back
  cost:  blob bookkeeping on the undo path (diff the entries before
         and after the step); Redo of an attach silently does nothing
C_keep_while_redoable:
  what:  free_unnamed keeps a row an open session's history can still
         name, and the undo queues the delete only when the session
         closes with the entry still off
  for:   undo and redo both keep working
  cost:  the sync crate's free has to learn what the core's open
         sessions could name; the delete moves to close time, and a
         process that dies before it leaves the orphan again
```

# Goal

No undo or redo leaves a note naming an address whose bytes are gone,
and no picture taken off a note by undo leaves its bytes on the
account with no delete owed.

# Acceptance Criteria

- Core test: a picture attached, then Undo, then a transfer pass; a
  Redo (if the chosen shape keeps one) finds the bytes, or no Redo
  brings the entry back. Seen red on today's code.
- Core test: a picture attached, uploaded, then Undo; the account is
  owed its delete (or the chosen shape states why none is owed and the
  entry cannot come back).
- `B101`'s tests stay green.
- `core/doc/architecture/attachments.md` and `document.md` say what
  undo does to a picture, and why; ADR-0014 §5 still holds as written,
  or the change names it.
- The core gate in `CLAUDE.md` is clean.

# Evidence

- `B101`'s `30-plan.md`, Risks: "an Undo of an attach takes the entry
  off without queuing a delete; a transfer pass then forgets a
  still-pending blob's only bytes (`free_unnamed`, 'no note ever named
  the address'), and a Redo names an address with no bytes anywhere."
- `core/crates/keepclone-sync/src/blobs.rs` `free_unnamed`,
  `queue_delete`, `addresses_notes_name`
- `core/crates/keepclone-sync/src/transfer.rs` `transfer_steps`
- ADR-0014 §5 ("Deleting is explicit") and its consequence "Nothing
  finds an orphan"
