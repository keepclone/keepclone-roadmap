# Preserve Keep timestamps on import

# Abstract

Imported notes must not all look new

# Context

notes.createdAt and updatedAt already exist on the row and in the payload,
so this is import-side only.

# Goal

Map createdTimestampUsec and userEditedTimestampUsec instead of stamping
now(). Two constraints follow: the import must be able to write a note
without the repository overwriting updatedAt (see the touch rule), and a
trashed Keep note needs trashedAt rather than inheriting the edit time.

# Acceptance Criteria

- Imported notes carry Keep's created and last-edited timestamps.
- The import can write a note without the repository overwriting updatedAt.
- A trashed Keep note gets trashedAt, not the edit time.

# Evidence

- notes_table.dart
- note_snapshot.dart:43-44
- B004
