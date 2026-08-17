# Commit

```text
feat(notes): discard an empty new note to the trash

Backing out of a note that was just created and never written in trashes
it and says `Empty note discarded`, the way Keep does. A title or body
text is content; labels, pinning and archiving are not. An existing note
the user emptied is an edit, and stays.
```

# Summary

Closing an editor already settled the note — commit on close, or release a
version that waited out the session. It now settles a third way: a note the
session was opened on at its creation that still holds nothing is
**discarded**, which means trashed.

Trashing is the whole of it. The trashed state syncs as an ordinary
snapshot, every device converges on it, and the retention window drops it
seven days later
(`doc/adr/0013-deletion-via-tombstone-and-purge.md`), so the discard needs
no mechanism of its own. It runs before the commit on close, so what reaches
the account is the trashed note rather than an empty live one corrected a
moment afterwards.

**Empty** is one predicate: no title, no body text. Labels, pinning and
archiving are not content, so a pinned, labelled note with no words in it is
still discarded — Keep's reading, confirmed against Keep.

# Changes

- `notes/domain/note_content.dart` (new) — `holdsContent(title:, document:)`,
  the one place that says what counts.
- `notes/domain/note_service.dart` — `endSession(noteId, discardIfEmpty:)`
  and `_discardIfEmpty`, which reads the note back from the database and
  trashes it; `discardedNotes`, a notice stream like `copyNotices`.
- `notes/domain/editor_session.dart` — `justCreated`, carried into
  `endSession`; and `_track`/`_settle`, so the session waits for its last
  write before deciding anything.
- `notes/presentation/note_editor/note_editor_screen.dart` — carries
  `justCreated`.
- `notes/presentation/notes_list/{notes_list_screen,notes_list_cubit}.dart`
  — the button says the note is new, and the screen shows the snackbar. The
  editor has closed by then, so this is the screen that can still say
  anything.

**Two bugs found on the way**, both of which would have bitten in
production:

- `EditorSession` settled ahead of its own last write, so closing could read
  the note as it was one keystroke ago — and trash one that had just been
  typed into.
- `_discards.add` threw on a closed controller when the app was torn down
  while a session was still settling. Every notice now goes through
  `_announce`; `copyNotices` had the same latent hazard on the same path.

# Tests

`fvm flutter analyze` clean; `fvm flutter test` 744 passing.

New, in `note_service_test.dart`: a new note nobody wrote in is trashed on
close and announced; a label, a pin and an archive do not save it; what goes
out is one trashed version rather than an empty live one. And three notes
that are kept — a title, body text, and an existing note that was emptied.

New, in `notes_list_screen_test.dart`: the path the user takes — button,
back, snackbar, and the note out of the list — and the same with a title
typed, which keeps the note and says nothing.

# Documentation

- `frontend/doc/architecture.md` — "Closing an editor settles the note",
  including what "empty" means and why the discard needs no machinery.
- `doc/architecture.md` — one paragraph beside trashing, since discarding
  *is* trashing.

# Follow-up

- A discarded note is only visible again once **F011** builds the trash
  screen. Until then it is gone from the user's point of view, which is what
  the snackbar says.
- Two test-infrastructure findings, recorded in `40-log.md` and worth adding
  to `frontend/doc/architecture.md`'s "things that bit us" if they bite
  again: a drift stream's `.first` never completes inside `testWidgets` and
  hangs the runner with no diagnostic; and in `app_test` a pushed route is
  not unmounted by the test body at all, so an editor left open settles
  after the database has closed. `EditorSession._settle` logs rather than
  throws, which is safe because `scheduled_snapshots` still owes whatever
  snapshot it missed.
