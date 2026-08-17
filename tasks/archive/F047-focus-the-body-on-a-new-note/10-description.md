# Open a new note with its body focused

# Abstract

Creating a note lands in an editor with nothing focused and no keyboard

# Context

Tapping the compose button on the notes list creates a note and pushes
`NoteEditorScreen(noteId: note.id, justCreated: true)`
(`notes_list_screen.dart:188`). The screen opens an `EditorSession`, builds
an `AppFlowyEditor` with the title `TextField` in its header, and focuses
none of it. The user arrives at an empty note with the keyboard closed and
has to tap before they can type the thing they just asked to write.

Keep focuses the body immediately: pressing its compose button opens the
keyboard with the caret in the note, and the title is reached by tapping it
or by shift-tabbing back. Opening an *existing* note in Keep does the
opposite — nothing is focused, the keyboard stays closed, and the note is
something you read until you tap into it.

The screen already knows which case it is in. `justCreated` is passed for
exactly this distinction and is documented as "the only thing that knows"
(`note_editor_screen.dart:64-70`); today it is used only to decide whether
backing out of an empty note discards it (`F006`).

# Goal

A note created for this screen opens with the caret in its body and the
keyboard up. An existing note opens as it does now: nothing focused, no
keyboard.

# Acceptance Criteria

- Opening the editor with `justCreated: true` places the caret at the start
  of the body and raises the soft keyboard, without the user tapping.
- Opening the editor with `justCreated: false` focuses nothing — not the
  body, not the title — and does not raise the keyboard.
- The title field is never the autofocus target in either case.
- A note that opens read-only — frozen by sync, or in the trash
  (`note_editor_screen.dart:158`) — focuses nothing whatever `justCreated`
  says, because there is nothing there to type into.
- A widget test covers both cases by driving the screen, asserting on where
  focus is rather than on whether a keyboard appeared.

# Evidence

- `frontend/lib/notes/presentation/notes_list/notes_list_screen.dart:188` —
  the only caller that passes `justCreated: true`
- `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart:64-70`
  — what `justCreated` means and why the note itself cannot say it
- `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart:195-206`
  — the editor and the title field, neither of which asks for focus
- `appflowy_editor` 6.2.0 already offers this: `AppFlowyEditor.autoFocus`
  places the caret at the start of the body on the first frame, and the
  keyboard follows from the `uiEvent` reason it uses. Nothing has to be
  written by hand — see `30-plan.md` for the chain and the line numbers.
- User report, 2026-08-15
