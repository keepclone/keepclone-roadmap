# Execution Prompt

Migrated from the legacy roadmap. Read `10-description.md` first: this
prompt assumes its context and evidence and does not repeat them.

---

Add NoteRepository.applyRemote(recordId, NoteSnapshot) performing the
whole-note overwrite - notes row, note_labels, documents - without queueing,
and have SyncRepository._applyNote delegate to it exactly as _applyLabels,
_applyDevices and _applySettings delegate to theirs. Delete the inline drift
statements and the feature-repository imports the sync layer no longer
needs. The existing sync tests are the contract; add one asserting a remote
note applies without producing a queue row. Update
frontend/doc/architecture.md if it describes the old intake. Run `fvm
flutter analyze` and `fvm flutter test`.
