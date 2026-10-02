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

`N` is the account's trash window, not a fixed 7.

## What Keep does, and why this asks anyway

Keep's editor Delete moves the note to the trash at once, closes the
note and offers Undo in a snackbar on the list. It asks nothing. The
maintainer chose to ask (`F049`), because the note leaves every device
and the Undo snackbar is gone in a few seconds. A feature the old
client had is kept. Keep's way stays the alternative, open to veto
(`30-plan.md`, the fork).

## What the new shell already has

The list asks the same question before a batch trash:
`confirmTrashNotes` in `mobile/lib/notes/list/widgets/confirm_trash.dart`
takes the window `TrashWindow` answered and asks the singular question
for one note. The list may reach the editor slice, and the editor may
not reach the list (`mobile/doc/slices/editor/meta.yml`). So the
function moves into the editor slice and the list reaches it through
the edge it already has. The words do not change.

## Out of scope: the Undo after the editor trashes

The old client also offered Undo after the editor trashed a note. The
new shell does not: the editor pops and the list says nothing. That is
a separate finding, not this task.

# Goal

Delete in the editor's more sheet asks the list's question, with the
account's own window, before the note goes to the trash.

# Acceptance Criteria

- Delete in the more sheet opens "Delete note?" with the list's body
  sentence, where N is the window `TrashWindow` answers.
- Cancel, or tapping outside the dialog, sends no `Trash` and leaves
  the editor open.
- Delete sends one `Trash` and closes the editor, as today.
- A window that cannot be read asks nothing and sends nothing, and
  says the list's sentence, "The trash could not be read. Try again."
- A trashed note's more sheet (Restore, Delete forever) is unchanged.
- `confirmTrashNotes` is one function in the editor slice, called by
  the list and the editor. `cairn arch check` reports no error.
- Widget tests cover the first four criteria. Each fails on today's
  code.
- The editor page, `mobile/doc/architecture/editor.md`, says the more
  sheet's Delete asks first, and why.
- The mobile gate in `CLAUDE.md` is clean.

# Evidence

- Device check of 2026-09-24, a debug build of main at `044e912`, by
  the maintainer on a Galaxy S23 with the emulator as the second
  device: `F140` step 1 passed, and Delete in the editor's more sheet
  trashed the note without asking first. `F140`'s result records it
- `mobile/lib/notes/editor/note_editor_screen.dart`, `onDelete` and
  `_trash`
- `mobile/lib/notes/list/widgets/confirm_trash.dart`,
  `confirmTrashNotes`; `mobile/lib/notes/list/notes_list_screen.dart`,
  `_trashSelection`
- `F049` (archive) and
  `frontend/lib/notes/presentation/trash/widgets/trash_confirmations.dart`
