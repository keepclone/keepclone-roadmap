# Have EditorSession read note state rather than mirror it

# Abstract

Session state forks from the database

# Context

updateTitle, togglePinned and toggleArchived write through the repository
and then patch the in-memory Note with copyWith - updateTitle invents its
own DateTime.now() and the toggles do not touch updatedAt at all, so the
session's copy is knowingly wrong in a field the list sorts by.

`T016` rewires `EditorSession` to take services rather than three
repositories, and is ordered before this task for that reason — doing this
one first means writing the same three methods twice. It does not do this
task's job: the `copyWith` patching survives that move untouched.

# Goal

Reload after each mutation or watch noteRepository.watchNote(id); the watch
also closes the note half of U001.

# Acceptance Criteria

- updateTitle, togglePinned and toggleArchived no longer patch the in-memory
  Note with copyWith.
- The session's updatedAt always equals the stored value: no invented
  DateTime.now(), and no toggle that leaves it untouched.
- The notes list ordering reflects a toggle immediately.

# Evidence

- architecture-and-drift-review.md A6
- editor_session.dart:148-204
