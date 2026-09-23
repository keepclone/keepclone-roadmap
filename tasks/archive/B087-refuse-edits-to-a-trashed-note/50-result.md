# Result — B087

## Commit

On branch `review/B087`, `6a34cb1` (the executor's `65029f1` on
`fix/B087-refuse-edits-to-a-trashed-note` with the review's two doc
corrections, 40-log.md "Review"), one commit on `044e912`:

```text
fix(notes): refuse an edit to a note that is in the trash

The core ran every editor operation, undo, redo and list write on a
note without reading its trash stamp, so a keystroke racing a pulled
trash wrote into a trashed note; Keep edits nothing in the trash. A
second Trash also stamped the note again and restarted its window,
against ADR-0013.

Each write into a trashed note now answers Failure::NoteInTrash and
writes nothing; Restore, DeleteForever and MoveNote answer as before.
A second Trash answers Done and keeps the first stamp. The Flutter
bindings are regenerated, and the editor's tests name the variant.

Closes B087
```

## Summary

A trashed note takes no write but its two ways out. `write()` consults
one list (`writes_into_the_note`: `Edit`, `Undo`, `Redo`, `SetPinned`,
`SetArchived`, `SetColour`, `AddLabel`, `RemoveLabel`) before it
dispatches, reads the note through `Account::note` and `Standing::of`
(the open session's note, so a pulled trash is already in it), and
answers `Failure::NoteInTrash { note_id }` with nothing written and no
event. The check runs before the command's own, so a trashed note no
session holds answers `NoteInTrash`, not `NoteNotOpen`; a read that
fails decides nothing. `trash()` answers `Done` without writing for a
note already trashed, so the stamp and the window are the first
trash's and the next pass pushes nothing. `MoveNote`, `Restore`,
`DeleteForever`, `OpenNote`, `Note`, the carets and the views are
unchanged. The veto table V1–V9 was followed as it stands.

## Changes

```yaml
core/crates/keepclone-core/src/application/messages.rs:
  Failure::NoteInTrash { note_id }, beside NoteNotInTrash, documented
  with the commands it answers and the pull race that reaches it
core/crates/keepclone-core/src/application.rs:
  writes_into_the_note, the one list; write() refuses before dispatch
core/crates/keepclone-core/src/application/notes.rs:
  refused_in_the_trash and stands_in_the_trash; trash() is a no-op on a
  trashed note
core/crates/keepclone-core/tests/application_editor.rs:
  eight tests replace an_edit_after_the_trash_leaves_the_stamp_at_the_
  trash (its premise was the bug): text edit refused and nothing
  written or raised; every operation kind (title, delete, mark,
  checkboxes, CaretMoved, attach); picture removal; trash pulled while
  open; restore then the same edit applies; undo/redo refused, the step
  kept and undone after a pulled restore; closed trashed note answers
  the trash; a live closed note still NoteNotOpen and a missing note
  never NoteInTrash
core/crates/keepclone-core/tests/application.rs:
  the five list commands refused with no event and no register moved;
  MoveNote, OpenNote + Note, Restore, DeleteForever answer as before;
  a second trash keeps the first stamp and pushes no row
core/bindings/flutter/src/frb_generated.rs,
mobile/packages/keepclone_core/lib/src/rust/** (3 files):
  regenerated; the variant and the index shift after it, nothing else
mobile/test/notes/editor/open_note_editor_test.dart:
  the two F140 tests refuse with Failure.noteInTrash
core/doc/architecture/application-api.md, mobile/doc/architecture/editor.md:
  see Documentation
```

## Tests

```yaml
core:   cargo fmt --check clean; clippy --all-targets -D warnings clean;
        cargo test --no-fail-fast 1046 passed / 0 failed / 39 ignored
        (baseline 1036: +11 new, -1 replaced)
        cargo build -p keepclone-flutter builds
bindings: generate run twice, second run moves nothing; collision check
        prints nothing; packages/keepclone_core analyze clean
mobile: dart format 0 changed; flutter analyze clean; flutter test
        1352 passed
greps:  Failure_NoteInTrash in frb_generated.dart 3; NoteInTrash in
        application-api.md 7; the 'in the trash' stand-in gone; the old
        test gone; account/, keepclone-sync, keepclone-document, api.rs
        and mobile/lib untouched
red first: every new behaviour test red against the code without the
        fix (40-log.md); the plan's mutation table all red, two after a
        fix recorded in the log
not run: fvm flutter test tool/measure (named only as a risk)
```

## Documentation

- `application-api.md`: the vocabulary block names `NoteInTrash` on the
  list writes, `Edit`, `Undo` and `Redo`; a block beside
  "DeleteForever refuses a note that is not in the trash" gives the
  rule, the commands, the check's order, the in-flight case, why
  `MoveNote` is left out and that a pass's merge is not refused; a
  second block says a second `Trash` writes nothing; the Note's
  `trashed_at` entry says the core refuses writes to an opened trashed
  note.
- `editor.md`: "a keystroke in flight" names `NoteInTrash`.
- ADR-0013 left alone: its revision of 2026-08-11 already says what this
  makes true.

## Follow-up

- A no-op `Trash` on a note an editor holds open still raises that
  editor's `NoteChanged` through `write_and_follow`, as any `Done` list
  write does. Harmless (a redraw), noted rather than special-cased.
- V8's cost stands: a label or picture command raced by a pulled trash
  says its own "could not ... Try again." in the shell.
- The review confirmed the restore-then-undo hole in the shipped app: a
  Restore sent while the note is open (F140's snackbar) is an undo step,
  so Undo trashes the note again and Redo is then refused. The fix is
  in account/ (write TrashedAt outside undo); a task for the lead.
