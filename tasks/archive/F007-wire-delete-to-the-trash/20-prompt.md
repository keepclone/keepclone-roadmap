# Execution Prompt

Migrated from the legacy roadmap. Read `10-description.md` first: this
prompt assumes its context and evidence and does not repeat them.

---

Wire the editor more-menu's delete to NoteRepository.trash(noteId), pop the
editor and remove the note from the list, with an undo snackbar if it is
cheap. This is the first time the whole deletion path - trashed snapshot,
retention window, DELETE /sync/records/{id} - runs outside tests, so verify
it against a real backend with test/integration/live_backend_sync_test.dart,
not only in unit tests. There is no trash screen until F011; the note simply
leaves the view. Run `fvm flutter analyze` and `fvm flutter test`.
