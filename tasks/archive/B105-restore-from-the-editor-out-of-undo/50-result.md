# Result — B105

## Commit

```text
fix(notes): keep a restore sent from the open editor out of its undo

A Trash or Restore of a note an editor held open went through the
session as an ordinary register write, so it became an undo step: Undo
after a Restore put the note back in the trash, and Redo was then
refused NoteInTrash. The trash stamp is now written through the
session in one commit outside undo, as the label strip is; every other
register stays an undo step.

Closes B105
```

Committed on `fix/B105-restore-from-the-editor-out-of-undo` as one
commit over 2b14a55.

## Summary

The `TrashedAt` register, written to a note a session holds open, now
goes through `Session::write_trash_stamp`: commit what is pending, write
the stamp uncommitted, `commit_outside_undo()` when it wrote. The rule is
keyed on the register in `NoteWrite::on_session`, so Trash and Restore
both follow it and no command can write the stamp as an undo step. A
note no session holds is written as before; pinned, archived, colour and
rank stay undo steps. No message changed.

## Changes

- `keepclone-document/src/editor/text.rs`, `editor.rs`:
  `editor::write_trash_stamp`, uncommitted, the held stamp writes nothing
- `keepclone-document/src/session.rs`: `Session::write_trash_stamp`,
  shaped like `strip_labels`, documented why it is no undo step
- `keepclone-core/src/account/notes.rs`: `on_session` routes `TrashedAt`
  there; doc comments on `set_note_meta` and `apply_to_note`
- `keepclone-core/tests/application_editor.rs`: five behaviour tests
- `keepclone-document/tests/session.rs`: five tests of the method,
  one a guard that a pending write is committed before the stamp

## Tests

- Core gate: fmt, clippy clean; `cargo test` 1056 passed, 0 failed,
  39 ignored (1046 before the change, + 10)
- Red before, green after: restored-from-trash has nothing to undo;
  trash sent open then restore has nothing to undo; "milk" then Trash
  sent here then Restore: Undo "" / Redo "milk", live; the same with the
  trash pulled from another device. Output in `40-log.md`
- Guard: pinning an open note is still an undo step
- Session tests red-checked by mutation: all five fail when the stamp
  is committed as a step; the pending-write guard fails when the
  pending commit is dropped

## Documentation

- `core/doc/architecture/application-api.md`: the trash section's undo
  sentence; the exception under "A list command on an open note is an
  undo step"; the MoveNote "like any register" sentence, reflowed
- `core/doc/architecture/document.md`: the rule list (three writes
  outside undo), the operation table, and a paragraph in the trap
  "A write the session makes on its own has to be kept out of undo"
  (its binds already covered both files; none added)
- No ADR edit, per the Boundaries

## Follow-up

None found.

## Device check

```yaml
date:    2026-09-24
by:      the lead's agent
build:   a debug build of main at e6a87a6, APK sha256
         1db3685b2b597c9f6f9ea8ba6c74050a45f133bfbd6bae0cb724d5acd3171cc8
device:  emulator-5554
frames:  {keepclone}/screenshots/checks-e6a87a6
```

- **Restore from the open editor on a note trashed here: PASS.** A
  trashed note opened from Trash: the snackbar's Restore keeps it
  open; after typing and one Undo, Undo is disabled and the note stays
  live. Frames: `B105-trashed-snackbar.png`,
  `B105-restored-undo-state.png`, `B105-undo-after-restore.png`.
- **The trash pulled from another device:** not walked. It goes
  through the same stamp write, and the core's tests cover it.
