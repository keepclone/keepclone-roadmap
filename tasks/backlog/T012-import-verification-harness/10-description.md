# Import verification harness

# Abstract

Prove the import lost nothing

# Context

The milestone's goal is that no user information is lost, and nothing today
makes that claim falsifiable.

**The fixture archive is no longer built here.** Moved to `U004` on
2026-08-25: `U004` has to open a real archive anyway to decide the mapping,
the fixture is derived from that one, and a fixture that only appears after
the importer cannot guide the four mappers that precede it. This task
consumes it and owns the diff.

# Goal

Import `U004`'s fixture archive into a fresh account, read it back, and diff
it field by field against the source - with the diff allowed to contain only
what `F019`'s report declared unmapped. This is the test that makes the
milestone's goal falsifiable, and the regression net for every later change
to the note model.

# Acceptance Criteria

- The fixture archive `U004` produced is imported into a fresh account, read
  back, and diffed field by field against the source.
- The diff may contain only what the import report declared unmapped: the
  report and the diff are checked against each other, not read side by side.
- **The checklist model is diffed as the model, not as a document.** A
  ticked line sank and carries a rank (`ADR-0007`), so a field-by-field diff
  against `listContent` compares the note's reading order to Keep's, not the
  raw node order.
- The harness stands as the regression net for later changes to the note
  model.

# Evidence

- U004 - the mapping, and the fixture this reads
- F019 - the report the diff is checked against
- F020 - the importer under test
- ADR-0007 - why the checklist round-trip is not a plain node comparison
- CLAUDE.md testing rules
