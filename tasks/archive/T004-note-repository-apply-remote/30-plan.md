# Analysis

Position 12 of 34 in the v1 execution order.

The structural pivot of v1: one remote-intake funnel. U001, B004 and T005
all get smaller once notes stop being written raw in the sync layer.

# Files to Modify

- `frontend/lib/notes/data/note_repository.dart` — the new method.
- `frontend/lib/sync/data/sync_repository.dart` — dispatch, and the class
  comment claiming it writes the rows itself.
- `frontend/lib/main.dart` and the five test fixtures that build a
  `SyncRepository`.
- `frontend/test/notes/note_repository_test.dart` — the intake tests.
- `frontend/doc/architecture.md`, `doc/adr/0023-*`, `doc/adr/0024-*`.

# Task Checklist

- [x] Add NoteRepository.applyRemote(recordId, NoteSnapshot) performing the
      whole-note overwrite - notes row, note_labels, documents - without
      queueing, and have SyncRepository._applyNote delegate to it exactly as
      _applyLabels, _applyDevices and _applySettings delegate to theirs.
- [x] Delete the inline drift statements and the feature-repository imports
      the sync layer no longer needs.
- [x] The existing sync tests are the contract; add one asserting a remote
      note applies without producing a queue row.
- [x] Update frontend/doc/architecture.md if it describes the old intake.
- [x] Run `fvm flutter analyze` and `fvm flutter test`.

# Risks

- **Scope creep into the deletion path.** `_forget` and
  `notesPastTrashRetention` also name note tables. Neither carries
  per-column knowledge, and `_forget`'s note deletes are inseparable from
  the queue delete beside them, so both stay — see `40-log.md`.
- **`ADR-0023` reads as built afterwards.** It is not: the dispatch is
  still a `switch` in `sync/`. Recorded as a revision on the ADR rather
  than a status change.
