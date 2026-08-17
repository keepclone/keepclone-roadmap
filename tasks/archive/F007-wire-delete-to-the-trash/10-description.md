# Wire delete to the trash

# Abstract

Nothing in the UI can trash a note

# Context

NoteRepository.trash/restore and SyncEngine's retention purge exist and are
tested, but nothing calls trash, so the whole deletion path - tombstone,
retention window, DELETE /sync/records/{id} - has never run outside tests.

# Goal

Wire the more menu's delete to trash(noteId) and remove the note from the
list. The trash screen itself is F011; until then a deleted note is simply
gone from view, which is enough to exercise the path end to end.

# Acceptance Criteria

- The editor's delete trashes the note, pops the editor and removes it from
  the list.
- The whole deletion path - trashed snapshot, retention window, DELETE
  /sync/records/{id} - is verified against a real backend, not only in unit
  tests.
- No trash screen is implied: the note simply leaves the view.

# Evidence

- note_repository.dart:51-155
- sync_engine.dart:194-201
- ADR-0013
