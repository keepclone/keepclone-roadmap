# Repair golden_path_check.py

# Abstract

The cited on-device check cannot run

# Context

tool/golden_path_check.py queries notes.labels_json, note_changes,
document_changes and sync_metadata_entries - all dropped - and its docstring
describes a mock sync layer, yet frontend/CLAUDE.md, frontend/README.md and
backend/doc/architecture.md all cite it as the on-device check.

The repair-or-retire fork this task was created with is closed: the check
is repaired, not retired. It stays at the end of v1, against a schema
that has stopped moving, so the rewrite happens once instead of being
reworked by every task that changes the local schema. From v2 on, work
that changes the schema or the golden path updates the check in the same
pass.

# Goal

Rewrite the check against the current schema and the login screen so it
runs, and keep the three citations pointing at a tool that works.

# Acceptance Criteria

- The tool runs against the current schema and the login screen, covering
  the v1 golden path: enrol, create, edit, format, label, delete, sync.
- Its output against a device or emulator is recorded in 50-result.md.
- The citations in frontend/CLAUDE.md, frontend/README.md and
  backend/doc/architecture.md describe what the repaired tool actually
  does.
- frontend/CLAUDE.md states that a change to the local schema or to the
  golden path updates this check in the same pass, so the citation cannot
  go stale again.
- It covers the golden path as v1 actually ships it — including
  `trashedAt` from B004 and delete-to-trash from F007 — not the path that
  existed when this task was written.

# Evidence

- golden_path_check.py:425-455
