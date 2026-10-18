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

Found in `D045`'s preparation, 2026-10-18; read at 08e5928e, and again
at dd3a1423 for the plan. Not reproduced: the effect on screen (what
the tile draws on each device) is inferred from the code. The plan's
first step is the test that shows it.

```yaml
the mechanism:
  core/crates/keepclone-core/src/account/attachments.rs:
    attach_picture: session.add_attachment puts the entry on the open
      session, then engine.write_note_with_blob stores the entry and
      the sealed bytes in one transaction. Refused, both roll back; the
      session keeps the entry
    remove_attachment: session.remove_attachment, then
      write_note_removing_blob (the entry off, the blob's delete
      queued). Refused, both roll back; the session keeps the removal
  core/crates/keepclone-core/src/account/notes.rs:
    edit_note and refresh_open_note: the next write of the note stores
      the session's whole document through plain engine.write_note, no
      blob and no delete with it
    refresh_open_note runs in every record step of a pass; while a note
      is open a pass runs every five seconds, so the entry is usually
      stored within seconds, typing or not
  core/crates/keepclone-sync/src/engine.rs:
    write_note_with_blob, its comment: "an address never reaches a note
      without bytes behind it, which is the one thing content
      addressing cannot recover from"
the person's side (B156, done):
  mobile/lib/notes/editor/open_note_editor.dart: a refused attach
    locks the editor and the pick says, per picture, what did not go
    on; the person has no reason to look again
```

`D045` documents the general behaviour (a write the store refuses has
already moved the open session) under a trap in
`core/doc/architecture/application-api.md`, "A refused write leaves the
open note ahead of its row", and names this task as the defect the
picture case is.

Google Keep: a picture that could not be added is simply not on the
note, and one that could not be removed is still there.

Decided (under a lead, each open to veto in `30-plan.md`):

- **The fix's shape.** When the store refuses an attach's or a
  remove's write, the session is put back to exactly what it held
  before the picture's change: no entry added, none taken off, nothing
  written to the note's history. Every other refused write keeps
  `D045`'s rule (the session stays ahead of its row), so `B156`'s lock
  keeps its reason.
- **The undo stack after such a refusal starts empty.** The mobile
  editor is locked by that refusal, and leaving it closes the session,
  which empties the stack anyway.
- **A refused `KeepCopyContent`** (pictures taken off an open note or
  copy without their deletes) is not this task's: it leaves bytes
  stored, breaks nothing on screen, and stays a named defect in the
  trap.
- **No repair** of a picture already stored this way: nothing has
  shipped.

# Goal

No write the core stores puts a picture on a note without the
picture's bytes stored beside it, and none takes a picture off a note
without queuing its delete, after an attach or a remove the store
refused.

# Acceptance Criteria

- After an attach refused at its write, the open note no longer shows
  the picture, and no later write of that note (an edit, an undo, a
  pass's refresh, the close) stores its entry: another device never
  reads it.
- After a remove refused at its write, the picture stays on the note:
  no later write takes the entry off, and a later remove the store
  takes queues the blob's delete.
- Edits made in the note after either refusal reach the other devices
  as they were made.
- An attach and a remove that the store takes behave as today, the
  undo stack included.
- `D045`'s trap says what the picture writes now do and stays true of
  every other write; `B156`'s lock paragraph in
  `mobile/doc/architecture/editor.md` is true of the code after the
  change.

# Evidence

- `core/crates/keepclone-core/src/account/attachments.rs:177-234`,
  `core/crates/keepclone-core/src/account/notes.rs:465-487, 626-650`,
  `core/crates/keepclone-sync/src/engine.rs:979-1046`, at dd3a1423
- `D045`'s `30-plan.md`, "The picture case"
- `B156`'s result: the refused attach locks and is said per picture
