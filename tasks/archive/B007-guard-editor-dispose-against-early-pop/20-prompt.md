# Execution Prompt

Migrated from the legacy roadmap. Read `10-description.md` first: this
prompt assumes its context and evidence and does not repeat them.

---

In frontend/lib/notes/presentation/note_editor/note_editor_screen.dart, make
_titleController nullable (or initialise it eagerly with empty text and set
.text when the session resolves) and null-guard its disposal, matching the
_session?.dispose() on the line above. Add a widget test that opens the
editor and pops before the session future completes. Run `fvm flutter
analyze` and `fvm flutter test`.
