# Add trashedAt and key trash retention off it

# Abstract

Retention is measured from the wrong clock

# Context

notesPastTrashRetention selects trashed = true AND updatedAt < now -
retention, but updatedAt means last edited. A trashed snapshot arriving from
another device carries that device's updatedAt, so a device offline longer
than the window purges the note on its first sync without it ever appearing
in a trash view.

# Goal

Add a nullable trashedAt column and payload field to replace the `trashed`
boolean and key retention off it. One column and one wire field now;
a data migration later.

# Acceptance Criteria

- notes carries a nullable trashedAt stamped when originally trashed would
  flip false to true and is cleared on restore.
- the boolean flag `trashed` is removed.
- trashedAt is part of NoteSnapshot, its JSON and applyRemote.
- SyncEngine.notesPastTrashRetention selects on trashedAt.
- How a reader treats a snapshot that lacks the field is decided and written
  down.
- ADR-0018 records the wire change and ADR-0013 and is updated to refer to
  `trashedAt` instead of  `trashed`.

# Evidence

- architecture-and-drift-review.md A4
- sync_repository.dart:256-268
- note_repository.dart:190-196
- ADR-0013
