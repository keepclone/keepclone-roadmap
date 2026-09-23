# Keep a Restore sent from the open editor out of its undo

# Abstract

A Restore sent while the note is open in the editor (`F140`'s snackbar
Restore) becomes an undo step. The next Undo puts the note back in the
trash with its first stamp, and Redo is then refused with
`NoteInTrash`. Restoring a note is not an edit the person expects
Undo to take back.

# Context

## What the code does now

`Command::Restore` runs `write_meta(note_id, TrashedAt, None)`
(`core/crates/keepclone-core/src/application.rs`). This ends in
`Account::set_note_meta` and `apply_to_note`
(`core/crates/keepclone-core/src/account/notes.rs`). When a session
holds the note open, `apply_to_note` writes through the session, and
the session records the write as an undo step. The doc comment above
`apply_to_note` states this cost for every register (pinned,
archived, colour, trash stamp).

`B087`'s review confirmed it with a probe (not kept): open a trashed
note, send Restore, and `can_undo` is true. Undo answers `Edited` and
the note is back in the trash with its first stamp. Redo then answers
`NoteInTrash`. `application-api.md` now describes this behaviour; it
does not say it is right.

## The suggested fix

Write `TrashedAt` outside undo, the way the label strip does.
`Session::strip_labels`
(`core/crates/keepclone-document/src/session.rs`) commits what is
pending, writes, and then calls `commit_outside_undo()`. Undo then
skips the write, and the person's own last edit is still the next
step. `B080` measured on Loro 1.16 that a commit outside undo splits
an open typing group into two steps and brings nothing back.

## Open questions (for preparation)

1. Only `TrashedAt` goes outside undo, or every write of the trash
   stamp through a session (Trash too). Trash from the open editor
   closes the editor, so Trash may never reach an open session in
   practice. Preparation checks this.
2. Pinned, archived and colour stay undo steps, as the doc comment on
   `apply_to_note` says. This task does not change that.
3. After a Restore sent here, does the next Undo take the edit made
   before the note was trashed? `B087` says a step refused in the
   trash is kept. The task checks that this still holds.

# Goal

A Restore sent while the note is open leaves no undo step. The next
Undo takes the person's last edit, and nothing puts the note back in
the trash.

# Acceptance Criteria

- After a Restore sent with the note open, Undo does not trash the
  note again. A test in `keepclone-core/tests/` (the editor or notes
  application tests) pins it and fails on today's code.
- An edit made before the note was trashed is still undone by the
  next Undo after the Restore, or the task says why it cannot be. A
  test pins the answer.
- A Restore on a note no session holds behaves as before.
- `core/doc/architecture/application-api.md`: the undo sentence says
  that a Restore sent here is no undo step, and why. The doc comment
  above `apply_to_note` says the same.
- The core gate in `CLAUDE.md` is clean.

# Evidence

- `B087`'s `40-log.md` (review, "Re-derived") and `50-result.md`
  (Follow-up): the probe and the suggested fix
- `core/crates/keepclone-core/src/application.rs`,
  `Command::Restore`
- `core/crates/keepclone-core/src/account/notes.rs`,
  `set_note_meta` and `apply_to_note`
- `core/crates/keepclone-document/src/session.rs`, `strip_labels`
  (the outside-undo shape)
- `core/doc/architecture/application-api.md`, the undo sentence
- `F140` (archive): the snackbar Restore that sends it
