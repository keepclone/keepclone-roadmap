# Execution Prompt

Migrated from the legacy roadmap. Read `10-description.md` first: this
prompt assumes its context and evidence and does not repeat them.

---

The repair-or-retire fork is closed: repair it. Do not delete the tool and
do not leave a third state.

Rewrite frontend/tool/golden_path_check.py against the current schema (it
still queries notes.labels_json, note_changes, document_changes and
sync_metadata_entries, all dropped) and the login screen, covering the v1
golden path - enrol, create, edit, format, label, delete, sync. Run it
against a device or emulator and paste the output into 50-result.md.

This task runs last in v1, so repair the check against the finished
schema - including trashedAt from B004 and delete-to-trash from F007 - and
do it once. Then make the citations in frontend/CLAUDE.md,
frontend/README.md and backend/doc/architecture.md describe what the tool
actually does, and state in frontend/CLAUDE.md that a change to the local
schema or to the golden path updates this check in the same pass, so the
citation cannot go stale again.
