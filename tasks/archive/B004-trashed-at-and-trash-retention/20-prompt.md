# Execution Prompt

Migrated from the legacy roadmap. Read `10-description.md` first: this
prompt assumes its context and evidence and does not repeat them.

---

Add a nullable trashedAt to frontend/lib/notes/data/notes_table.dart with a
drift migration, to NoteSnapshot and its JSON, and to applyRemote. Stamp it
in NoteRepository._write when trashed flips false to true, clear it on
restore, and change SyncEngine.notesPastTrashRetention to select on
trashedAt instead of updatedAt. Decide and document how a reader treats a
snapshot that lacks the field (older client, older version). Record the wire
addition in ADR-0013 and ADR-0018. Run `fvm flutter analyze` and `fvm
flutter test`.
