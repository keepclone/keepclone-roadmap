# Document that an edit the core refused stays in the open note

# Abstract

When the core refuses to store an edit, the open note keeps it anyway:
reading the note shows it, the next write the store takes stores it too
(the next edit, or the refresh every pass makes), and closing the note
before that drops it. No core doc says so, and five sentences say the
opposite ("A refused write command moved nothing", "every operation was
already stored"). Anyone changing the edit path, or deciding what the
app tells the person after a refusal, has to find it out again from the
code.

# Context

Found in `B156`'s preparation, 2026-09-27; read again at 08e5928e,
2026-10-18.

```yaml
the behaviour, core/crates/keepclone-core/src/:
  account/notes.rs:
    462-484   edit_note: run_on_session moves the session, then
              engine.write_note(...)?; an Err returns with the session
              already moved (Edit, Undo, Redo)
    1402-1421 apply_to_note: a register write (pin, colour, archive,
              labels, the trash stamp) to an open note, same shape
    359-364   note, 338-356 listed: an open note and its card are read
              from the session, not the row
    623-647   refresh_open_note, run by every record step of a pass
              (account.rs:395-416, 442-448): imports the row into the
              session, then writes the session's whole document
    406-409   close_note, 612-621 reopen_reset_note: the session is
              dropped; what only it held is gone
  account/attachments.rs:
    177-208   attach_picture: the session takes the entry, then
              write_note_with_blob stores the entry and the bytes in one
              transaction; refused, both roll back, the session keeps
              the entry
    216-234   remove_attachment: the same, with the blob's delete
  account/labels.rs:141-144 purge_label's comment already says it:
    "a rollback does not put them back, and the strip lands with the
    note's next write, as after any failed write to an open note"
  application/editor.rs:314-344, 383-392 edit, rewind: a refused write
    answers Refused; nothing reprojects
the sentences that say otherwise:
  core/doc/architecture/application-api.md:780-783 "A refused write
    command moved nothing, so it reprojects nothing and raises nothing"
  core/doc/architecture/application-api.md:1211-1214 ("What `Start`
    does to a session") "Closing seals, so nothing a person wrote is
    lost — every operation was already stored"
  account/notes.rs:414 close_open_notes: "Nothing written is lost —
    every operation was stored as it was made"
  application/editor.rs:217-218 close_note: "every operation was
    written as it was made"; 250 close_every_editor: "Closing seals,
    so nothing written is lost"
  account.rs:484 close: "An open note's edits are already stored."
true and left alone:
  core/doc/architecture/sync.md:698-709 (B050): "the write's
    transaction rolls back ... and the caller keeps its document"
  mobile/doc/architecture/editor.md:1162-1183, the lock's third cause
    (B156): the same fact from the shell's side
cairn context account/notes.rs: twelve traps, none on this
```

What it means, stated once for the next reader:

- a read of the note, and its card, answer text the row does not hold;
- the next write of that note the store takes stores the refused change
  with it, whether an edit or a pass's refresh;
- a close, a `Start`, a sign-out or a fork reset before that drops it
  for good;
- an undo step was taken on the session for a change the row never got.

The shell's answer to this (lock, say it) is `B156`'s and has landed.
Whether the core should instead roll the session back on a failed
write is not this task's; a reader who thinks it should files a task.

Decided (defaults open to veto in `30-plan.md`): the trap is a new
heading under "The editor session" in `application-api.md`; it binds the
four core files above and the mobile editor; the five untrue sentences
are corrected here; no test is added.

# Goal

The core's docs say, where the editor session is documented and bound
to the code that writes through an open session, that a refused write
leaves the open session ahead of its row, and what follows from it; no
sentence or code comment in the core says a refused write moved
nothing, or that every operation was stored, without saying of what.

# Acceptance Criteria

- `core/doc/architecture/application-api.md` has a heading under "The
  editor session" stating the claim, a `trap:` block binding
  `account/notes.rs`, `account/attachments.rs`, `account/labels.rs`,
  `application/editor.rs` and
  `mobile/lib/notes/editor/open_note_editor.dart`, then the prose;
  `cairn context` on each of those paths lists it.
- The prose says which writes move the session first, what a read
  answers after a refusal, what stores the change later, what drops it,
  and the undo step.
- The five sentences named in Context are true as written.
- `cairn arch check` reports no finding for the new block.

# Evidence

- The code and doc lines in Context, at 08e5928e
- `B156`'s description, "The path, at 8c044ab8", and its result: the
  same reading from the shell's side
- `B156`'s preparation, 2026-09-27
