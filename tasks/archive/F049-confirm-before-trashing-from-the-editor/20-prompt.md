# Execution prompt — F049

Make **Delete** in the note editor's more sheet ask before it trashes, and
name the account's own retention window in the question.

Read `10-description.md` first, then `30-plan.md`. Both decisions the plan
records are settled — do not reopen them:

1. The window is read in `NoteEditorScreen._trashNote` with
   `context.read<SettingsService>().current.trashWindow` and passed to the
   confirmation. `EditorBottomBar` gains nothing.
2. The undo snackbar stays.

## What to build

* `frontend/lib/notes/presentation/trash/widgets/trash_confirmations.dart`
  gains `Future<bool> confirmTrashNote(BuildContext, {required Duration
  window})`, reusing the file's private `_confirm`:
  title `Delete note?`, body `This note will be moved to the trash and
  permanently deleted from all your devices after ${window.inDays} days.`,
  action `Delete`.
  The file's library doc comment says it asks "before a purge" — that is no
  longer the whole truth once a reversible trash is asked about too. Rewrite
  it.
* `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart`:
  `_trashNote` reads the note service, the navigator, the messenger **and**
  the window before any `await`, asks, and returns untouched on a `false`.
  On `true` it does exactly what it does today.
* The doc comment above `_trashNote` (currently lines 227-239) argues there
  is nothing here to confirm. That is now false. Rewrite it to say what is
  confirmed and why the undo survives the confirmation — not to narrate the
  change.

## What to update in the same pass

* `frontend/tool/golden_path_check.py` — `step_delete` taps `DELETE` and
  then expects `TRASH_NOTICE`. It will hang on the dialog. Nothing fails
  when this script goes stale, which is why it goes stale.
* `frontend/doc/architecture/editor-screen.md` — the paragraph "Delete is
  the screen's, though the control is the bar's" states "Nothing asks for
  confirmation and nothing waits for the server". Half of that is now wrong.
* Tests, per `30-plan.md`.

## Out of scope

* The trash screen, `confirmDeleteForever`, `confirmEmptyTrash` and the
  label trash's own question.
* `doc/adr/0013-deletion-via-tombstone-and-purge.md`. The mechanism is
  unchanged: trashing is still an ordinary reversible edit. Only the UI now
  asks. Do not add an ADR entry.
* Anything in `backend/`.

## Done when

`fvm flutter analyze` is clean, `fvm flutter test` passes, and the
acceptance criteria in `10-description.md` all hold.
