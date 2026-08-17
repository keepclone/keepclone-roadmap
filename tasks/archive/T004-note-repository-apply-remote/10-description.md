# Give NoteRepository an applyRemote and route remote notes through it

# Abstract

Two different remote-intake styles

# Context

_applyLabels, _applyDevices and _applySettings delegate to their feature
repositories, but _applyNote writes notes, noteLabels and documents with
inline drift statements, duplicating knowledge NoteRepository claims
exclusively as the single funnel that mutates Note-domain state. Adding a
note column today means editing two files that do not import each other, and
the sync layer ends up depending on notes, settings and auth.

# Goal

Add NoteRepository.applyRemote(NoteSnapshot) and dispatch to it like every
other kind.

# Acceptance Criteria

- Remote notes are applied through NoteRepository.applyRemote, exactly as
  labels, devices and settings already are.
- The sync layer holds no inline note drift statements and no longer imports
  feature repositories it does not need.
- A test asserts a remote note applies without producing a queue row.
- frontend/doc/architecture.md describes the single intake funnel.

# Evidence

- architecture-and-drift-review.md A3
- sync_repository.dart:135-221
- note_repository.dart:9-17
