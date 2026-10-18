# Stop a copy's pictures staying stored for good when keeping the copy's content could not be saved

# Abstract

When the phone cannot save the copy review's "keep the copy's content"
(a full disk, for example) while the note is open in an editor, the
next save of that note still drops the pictures only the note had, but
nothing asks for their deletion. Their bytes stay on the phone and on
the server for good, counted against the account's storage, and no
note can show them again; nothing looks broken, so neither the person
nor the operator learns of it; for example, a note with photo A kept as
its copy without A is stored without A at the next sync pass after the
refused save, and A's bytes are never deleted.

# Context

Found in `B240`'s preparation, 2026-10-18, from reading the code at
dd3a1423; not reproduced.

```yaml
the mechanism:
  core/crates/keepclone-core/src/account/copies.rs:
    keep_copy_content -> Keeping::write: write_either writes the note's
      new content (write_content) and the copy's (give_up_pictures:
      every picture off, the trash stamp) through an open session when
      there is one, inside one checked write; write_copy_onto_note then
      stores both rows and queues the delete of each address in
      `dropped` (the pictures only the note had)
    refused, the checked write rolls back the rows and the deletes; an
      open session keeps the change (the doc comment of
      keep_copy_content says so)
  core/crates/keepclone-core/src/account/notes.rs:
    refresh_open_note, in every record step of a pass, and the next
    edit store the session's whole document through write_note, with no
    delete queued
  a retry of the keep:
    pictures_only_the_note_has reads the stored note; once a refresh
    has stored it without the pictures, `dropped` is empty and the
    retry queues nothing either
```

`D045` documents the general behaviour (a write the store refuses has
already moved the open session) in the trap "A refused write leaves the
open note ahead of its row", `core/doc/architecture/application-api.md`,
which names this case as a defect. `B240` fixes the same defect for an
attach and a remove by putting the session back when the store refuses
the write, and leaves this path alone (its plan's veto row 4). Its
put-back could likely serve here too, applied to both sessions.

Not checked: whether a shell can hold the copy itself open in an editor
during its review. If it can, the copy's next write stores it trashed
and without pictures while the note never took them, and the copy's
pictures are named by no note either.

## Open questions

- The shape: put both sessions back when the checked write fails, as
  `B240` does for one, or another way.

# Goal

A refused keep-the-copy leaves no picture's bytes stored that no note
names and no delete is owed for.

# Acceptance Criteria

- After a keep-the-copy refused at its write, with the note open in an
  editor, no later write of the note takes a picture off without its
  delete queued.
- A keep-the-copy the store takes behaves as today.
- `D045`'s trap is true of the code after the change.

# Evidence

- `core/crates/keepclone-core/src/account/copies.rs`
  `keep_copy_content`, `Keeping::write`, `write_either`,
  `give_up_pictures`, at dd3a1423
- `D045`'s result, the picture-case row; `B240`'s `30-plan.md`, veto
  row 4
