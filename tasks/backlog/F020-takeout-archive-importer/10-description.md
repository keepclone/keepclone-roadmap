# The importer: Takeout archive to account

# Abstract

Read the export, write notes, resume safely

# Context



# Goal

Take a Takeout archive (the Keep JSON files plus the attachment files beside
them), parse it, and write notes through the repository so every import goes
down the same funnel a user edit does. Idempotent by a stable derived key so
re-running does not duplicate, resumable after a failure mid-archive, and
offline - it writes locally and lets the normal queue push. Progress and the
report from F019 in the UI.

# Acceptance Criteria

- Notes are written through the repository, down the same funnel a user edit
  uses.
- Re-running an import does not duplicate notes: it is idempotent by a
  stable derived key.
- An import interrupted mid-archive resumes.
- The import writes locally and lets the normal queue push; progress and the
  report are visible in the UI.

# Evidence

- U004
- note_repository.dart
- ADR-0018
