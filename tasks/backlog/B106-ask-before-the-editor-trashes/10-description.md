# Ask before the editor's more sheet trashes a note

# Abstract

Delete in the editor's more sheet trashes the note and closes the
editor without asking. The old client asked first (`F049`), and the
list's batch trash in the new shell already asks. The editor has to
ask the same question.

# Context

## What the code does now

`NoteEditorScreen` passes `onDelete: () => unawaited(_trash())` to the
more sheet. `_trash` calls `_editor.trashIt()` and pops the screen
(`mobile/lib/notes/editor/note_editor_screen.dart`). Nothing asks
first. Found in the device check of 2026-09-24 (F140 step 1).

## What the old client did

`F049` (archive) added the question at the maintainer's request. The
old client's `confirmTrashNote`
(`frontend/lib/notes/presentation/trash/widgets/trash_confirmations.dart`)
asks:

> **Delete note?**
>
> This note will be moved to the trash and permanently deleted from
> all your devices after N days.
>
> [Cancel] [Delete]

`N` is the account's trash window, not a fixed 7. Keep itself trashes
without asking and offers Undo. The maintainer chose to ask, because
the note leaves every device and the Undo snackbar is gone in a few
seconds.

## What the new shell already has

The list asks the same question before a batch trash:
`confirmTrashNotes` in `mobile/lib/notes/list/widgets/confirm_trash.dart`
reads the window through `TrashWindow` and asks the singular question
for one note. The editor slice may not depend on the list slice
(`mobile/doc/slices/editor/meta.yml`). So the preparer decides where
the dialog lives: moved to a place both slices may reach, or a second
caller through a new edge. The words stay the same in both places.

## Open question (for preparation)

The old client also showed an Undo snackbar after the editor trashed a
note. Whether the new shell shows one after the editor closes is not
checked here. If it does not, that is a separate finding.

# Goal

Delete in the editor's more sheet asks the list's question, with the
account's own window, before the note goes to the trash.

# Acceptance Criteria

- Delete in the more sheet opens "Delete note?" with the list's body
  sentence, where N is the window `TrashWindow` answers.
- Cancel, or tapping outside the dialog, leaves the note as it was
  and the editor open.
- Delete trashes the note and closes the editor, as today.
- One function holds the dialog for the list and the editor, and
  `cairn arch check` is clean with the slice edge it needs.
- A widget test checks that confirming trashes and cancelling does
  not. It fails on today's code.
- `mobile/doc/architecture/` (the editor page) says the editor asks
  before it trashes.
- The mobile gate in `CLAUDE.md` is clean.

# Evidence

- Device check of 2026-09-24 on build `044e912`,
  `{keepclone}/screenshots/phone-checks-044e912.md`,
  F140 step 1
- `mobile/lib/notes/editor/note_editor_screen.dart`, `onDelete` and
  `_trash`
- `mobile/lib/notes/list/widgets/confirm_trash.dart`,
  `confirmTrashNotes`
- `F049` (archive) and
  `frontend/lib/notes/presentation/trash/widgets/trash_confirmations.dart`
