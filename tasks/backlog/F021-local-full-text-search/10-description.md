# Local full-text search

# Abstract

The search screen searches nothing

# Context

SearchScreen is a shell that says search is not built. Because the server
never sees plaintext, this needs a local index rather than a query parameter
- the one place the blind-server decision makes a feature harder.

Since ADR-0038 the index belongs in the core, over the core's SQLite,
and a shell only draws the results (F100's map); the Goal and criteria
below predate that and are re-scoped when this task is next updated.

# Goal

Build an FTS5 index in the local database over title and document text,
maintained by the same write funnel that updates the domain tables, with
results ranked and filtered by label, archived and trashed state.

# Acceptance Criteria

- Search returns results from a local index over title and document text.
- The index is maintained by the same write funnel that updates the domain
  tables.
- Results are ranked and filterable by label, archived and trashed state.
- No plaintext leaves the device to make search work.

# Evidence

- search_screen.dart:24
- ADR-0001
