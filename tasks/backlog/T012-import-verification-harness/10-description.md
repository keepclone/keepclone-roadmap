# Import verification harness

# Abstract

Prove the import lost nothing

# Context

The milestone's goal is that no user information is lost, and nothing today
makes that claim falsifiable.

# Goal

A fixture Takeout archive covering every field in the mapping, imported into
a fresh account, then read back and diffed field by field against the source
- with the diff allowed to contain only what F019's report declared
unmapped. This is the test that makes the milestone's goal falsifiable, and
the regression net for every later change to the note model.

# Acceptance Criteria

- A fixture Takeout archive covers every field in the mapping.
- It is imported into a fresh account, read back, and diffed field by field
  against the source.
- The diff may contain only what the import report declared unmapped.
- The harness stands as the regression net for later changes to the note
  model.

# Evidence

- U004
- F020
- CLAUDE.md testing rules
