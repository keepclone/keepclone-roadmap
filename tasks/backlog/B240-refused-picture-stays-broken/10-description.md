# Stop a picture the app said did not go on from appearing on the note, broken, on every device

# Abstract

When the phone cannot store a picture just added to a note (a full
disk, for example), the editor says it did not go on, yet seconds later
the note carries it anyway as a picture nobody can load, on this phone
and every other device. A person told their holiday photo failed finds
a broken tile on that note everywhere, with no copy of the bytes in the
app to repair it. Removing a picture under the same fault leaves it
stored on the device and the server for good.

# Context

Found in `D045`'s preparation, 2026-10-18; read at 08e5928e. Not
reproduced: the effect on screen (what the tile draws on each device)
is inferred from the code.

```yaml
the mechanism:
  core/crates/keepclone-core/src/account/attachments.rs:
    attach_picture (177-208): session.add_attachment puts the entry on
      the open session, then engine.write_note_with_blob stores the
      entry and the sealed bytes in one transaction. Refused, both roll
      back; the session keeps the entry
    remove_attachment (216-234): session.remove_attachment, then
      write_note_removing_blob (the entry off, the blob's delete
      queued). Refused, both roll back; the session keeps the removal
  core/crates/keepclone-core/src/account/notes.rs:
    edit_note (462-484) and refresh_open_note (623-647): the next write
      of the note stores the session's whole document through plain
      engine.write_note, no blob and no delete with it
    refresh_open_note runs in every record step of a pass
      (account.rs record_stepped, bring_open_notes_up); while a note is
      open a pass runs every five seconds, so the entry is usually
      stored within seconds, typing or not
  core/crates/keepclone-sync/src/engine.rs:
    write_note_with_blob (970-996), its comment: "an address never
      reaches a note without bytes behind it, which is the one thing
      content addressing cannot recover from"
the person's side (B156, done):
  mobile/lib/notes/editor/open_note_editor.dart: a refused attach
    locks the editor and the pick says, per picture, what did not go
    on; the person has no reason to look again
```

`D045` documents the general behaviour (a write the store refuses has
already moved the open session) under a trap in
`core/doc/architecture/application-api.md`, and names this task as the
defect the picture case is.

## Open questions

- **The fix's shape.** Either the core rolls the session back on any
  refused write (the general fix: it changes D045's trap and the
  premise of B156's lock, which says the session holds the unstored
  text), or attach and remove undo their own session change when their
  write is refused (narrow: only the picture writes change).
- **A picture already stored this way** on a device: nothing has
  shipped, so no repair of existing notes is expected; confirm.

# Goal

No write the core stores puts a picture on a note without the picture's
bytes stored beside it, and no write takes a picture off a note without
queuing its delete, whatever write before it was refused.

# Acceptance Criteria

- After an attach refused at its write, no later write of that note
  (an edit, an undo, a pass's refresh, the close) stores the refused
  picture's entry.
- After a remove refused at its write, no later write takes the entry
  off without the blob's delete queued.
- An attach and a remove that the store takes behave as today.
- `D045`'s trap, and `B156`'s lock paragraph in
  `mobile/doc/architecture/editor.md` if the shape changes what it
  says, are true of the code after the change.

# Evidence

- `core/crates/keepclone-core/src/account/attachments.rs:177-234`,
  `core/crates/keepclone-core/src/account/notes.rs:462-484, 623-647`,
  `core/crates/keepclone-sync/src/engine.rs:970-996`, at 08e5928e
- `D045`'s `30-plan.md`, "The picture case"
- `B156`'s result: the refused attach locks and is said per picture
