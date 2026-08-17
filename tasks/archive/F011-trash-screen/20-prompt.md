# Execution Prompt

Read `10-description.md` first: this prompt assumes its context and
acceptance criteria and does not repeat them. `30-plan.md` has the analysis
and the file list; every design question on this task was put to the user
and answered, so **implement what is written rather than re-deciding it**.

---

Build `TrashScreen` in `notes/presentation/trash/`, pushed from the drawer's
Trash tile the way Settings and Labels already are. It is its own screen and
not a `NotesView`: it shares only a grid with the notes list, and differs in
its app bar, its FAB, its card actions and its tap.

Five pieces:

1. **The screen** — app bar titled `Trash` with an overflow holding
   `Empty trash`; the dismissible banner; a grid of trashed notes over
   `NoteService.watchTrash()`; an empty state. No search bar, no sort order,
   no column toggle, no FAB.

2. **The banner** — reads the window from
   `SettingsService.current.trashWindow`, never a hard-coded seven days.
   Dismissal is a `DevicePreferences` key/value flag: it describes this
   installation, so it must not touch the settings record.

3. **Delete forever** — a note the user is finished with becomes purgeable
   at once. Add a notes-domain table of purge requests, union it into
   `NoteRepository.trashedPastWindow()`'s answer so
   `NoteRecordHandler.purgeable()` reports it, and withdraw the note's
   queued rows when the request is written. Do **not** reach for the
   transport from the notes domain: sync asks the domain what it has
   finished with and issues the `DELETE` itself
   (`doc/adr/0023-records-route-to-their-domain.md`). A requested note is
   hidden from `watchTrash()` and its row survives until the purge lands,
   which is what leaves the request owed rather than lost when offline.

4. **The read-only editor in trash mode** — add `trashedAt` to `Note` so the
   editor learns it from the row it already watches rather than from a flag
   the pusher passes. A trashed note disables the bottom bar except the more
   button, whose sheet offers restore and delete forever and nothing else.
   Tapping the title or body shows `Notes in Trash cannot be edited.` with a
   Restore action. Restoring or deleting forever pops the editor.

5. **ADR-0013** — a new dated revision saying a purge now has two triggers.
   The wording was settled with the user; `30-plan.md` carries it. Update
   `frontend/doc/architecture.md` in the same pass.

Tests: widget tests for the screen, the banner and its dismissal, empty
trash, and the editor's trash mode; a `NoteService`/repository test that a
delete-forever request makes the note purgeable ahead of its window; and a
case in `test/integration/live_backend_sync_test.dart` proving a note
deleted forever on one device is dropped by the other — the purge path is
already covered there by `a trashed note is purged once its window has run
out`, so follow it.

Run `fvm dart run build_runner build --delete-conflicting-outputs` after
touching `Note` or adding the table, then `fvm flutter analyze` and
`fvm flutter test`.
