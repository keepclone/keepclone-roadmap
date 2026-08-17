# Ask before the more menu trashes a note

# Abstract

Delete in the editor's more menu trashes and closes the note with no
question asked

# Context

Choosing **Delete** in the editor's more sheet calls `onDelete` straight
through (`editor_bottom_bar.dart:255`), which trashes the note, pops the
screen and offers an undo in a snackbar (`note_editor_screen.dart:240-257`).
The doc comment there argues there is nothing to confirm, because trashing
is an ordinary edit and reversible.

The user wants the question asked anyway, and the reason is in the answer
itself: the note leaves every device and is dropped for good after the
retention window. The undo is a snackbar that lasts a few seconds and is
gone when the user looks up; the rule it is undoing lasts a week.

Requested wording, translated from the German the user gave:

> **Delete note?**
>
> This note will be moved to the trash and permanently deleted from all your
> devices after 7 days.
>
> [Cancel] [Delete]

The seven days is not a constant. The account's window is
`ClientSettings.trashWindow` (`settings/domain/settings_service.dart:151`),
which `TrashBanner` already renders as `${window.inDays} days` for the same
reason — "so a device that has pulled a longer one says the longer one"
(`trash_banner.dart:9-25`).

The editor already confirms the one thing it does that cannot be undone,
through `confirmDeleteForever` (`trash_confirmations.dart`), which is the
shape a second confirmation should take rather than a dialog written inline.

# Goal

Trashing a note from the editor's more menu asks first, and names the
account's own retention window.

# Acceptance Criteria

- Choosing Delete in the more sheet opens a modal titled `Delete note?` with
  the body `This note will be moved to the trash and permanently deleted
  from all your devices after N days.`, and the actions `Cancel` and
  `Delete`.
- `N` is the account's configured trash window in days, read from settings,
  not a literal 7.
- Cancelling, or dismissing the dialog by tapping outside it, leaves the note
  untouched and the editor open.
- Confirming does exactly what Delete does today: trash, pop, and the undo
  snackbar.
- The dialog lives beside the other note confirmations in
  `trash/widgets/trash_confirmations.dart` rather than inline in the screen,
  since that file exists to hold this question in the places it is asked.
- The trash screen's own delete-forever confirmation is untouched.
- The doc comment above `_trashNote`
  (`note_editor_screen.dart:227-239`) no longer argues that there is nothing
  here to confirm, since that stops being true with this change.
- `frontend/tool/golden_path_check.py` still passes on a device: its
  `step_delete` taps Delete and waits for the trash notice, and the dialog
  now stands between the two.
- The editor's architecture doc no longer states that nothing asks for
  confirmation (`frontend/doc/architecture/editor-screen.md`).
- Covered by a widget test: confirming trashes, cancelling does not.

# Evidence

- User report, 2026-08-15, with the German wording and the instruction to
  substitute the configured timespan for "7 Tagen"
- `frontend/lib/notes/presentation/note_editor/widgets/editor_bottom_bar.dart:252-256`
  — `NoteAction.delete` calling `onDelete()` unguarded
- `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart:227-257`
  — `_trashNote`, and the comment arguing nothing needs confirming
- `frontend/lib/notes/presentation/trash/widgets/trash_confirmations.dart` —
  the shared confirmation shape
- `frontend/lib/notes/presentation/trash/widgets/trash_banner.dart:22-26` —
  the account's window rendered from settings

# Decisions

- **The undo snackbar stays** — confirmed by the user on 2026-08-15. A
  confirmation and an undo answer different
  mistakes: the dialog catches a tap the user did not mean, the snackbar
  catches a decision they change once the note is already out of the list.
  The undo is also the only affordance that reverses a trash which has
  already reached the other devices — it is a `restore` that clears the
  stamp and queues a snapshot of its own
  (`note_editor_screen.dart:246-256`) — so dropping it would remove reach
  the dialog does not replace.
- **The window is read from `SettingsService` in the editor screen**, not
  handed down through `EditorBottomBar`. The reasoning, and the alternative
  it was chosen over, are in `30-plan.md`.
