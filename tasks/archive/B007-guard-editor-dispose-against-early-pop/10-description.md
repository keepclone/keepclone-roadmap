# Guard NoteEditorScreen.dispose against an early pop

# Abstract

LateInitializationError when the editor is popped early

# Context

_titleController is a late final assigned inside
EditorSession.open().then(...), but dispose() disposes it unconditionally -
popping before the session resolves throws. _session?.dispose() one line
above is null-guarded, so the case was considered for one field and missed
for the other.

# Goal

Make the controller nullable or initialise it eagerly.

# Acceptance Criteria

- Popping the editor before the session future resolves does not throw.
- The title controller is disposed under the same null guard as the session.
- A widget test opens the editor and pops before the future completes.

# Evidence

- architecture-and-drift-review.md E3
- note_editor_screen.dart:25-61
