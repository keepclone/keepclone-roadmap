# The importer: Takeout archive to account

# Abstract

Read the export, write notes, resume safely

# Context

The assembly point of the milestone: `U004` decides the mapping and produces
the fixture archive, `F016`, `F017` and `F018` each map one part of a note,
and this is what walks an archive and drives them.

**It no longer waits on `F019`.** Flipped on 2026-08-25 - the import report
is produced by an import and cannot precede one. `F019` now follows this
task and this task shows what it produces.

**`F015` moved to `v2`** in the same pass, so attachments exist before this
runs rather than being built inside this milestone. The dependency stands;
only its milestone changed.

# Goal

Take a Takeout archive (the Keep JSON files plus the attachment files beside
them), parse it, and write notes through the repository so every import goes
down the same funnel a user edit does. Idempotent by a stable derived key so
re-running does not duplicate, resumable after a failure mid-archive, and
offline - it writes locally and lets the normal queue push. Progress in the
UI, and the report `F019` adds shown from the same place.

# Acceptance Criteria

- Notes are written through the repository, down the same funnel a user edit
  uses.
- Re-running an import does not duplicate notes: it is idempotent by a
  stable derived key.
- An import interrupted mid-archive resumes.
- The import writes locally and lets the normal queue push; progress is
  visible in the UI, with somewhere for `F019`'s report to be shown.
- **`textContent` becomes lines, verbatim.** No markup is inferred from the
  text - `* `, `- ` and `1. ` are characters after `F062`, and the
  transform that makes a bullet is a typing behaviour.
- It imports the fixture archive `U004` produced, which is what `T012` then
  reads back and diffs.

# Evidence

- U004 - the mapping, and the fixture this runs against
- note_repository.dart
- ADR-0018
- F062 `50-result.md` - why a text note is lines and nothing else
