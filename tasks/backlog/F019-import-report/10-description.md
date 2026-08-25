# Import report for everything not mapped

# Abstract

Tell the user exactly what did not come across

# Context

Sharees have no home until sharing exists, and any field the mapping cannot
place must still be accounted for.

**This task used to block `F020`, and the dependency ran the wrong way.**
Flipped on 2026-08-25. Its first acceptance criterion is "every import
produces a report", which no task shipping before the importer can meet: a
report is a feature of the import, not a precondition for it. `U004` decides
*what* must be accounted for and the mappers decide what each field becomes;
this task makes the accounting real, over an importer that already runs.

# Goal

Produce a per-import report - counts by note, what was mapped, what was
carried verbatim into content, what was skipped and why - stored with the
import so it can be read later. This is what makes the lossless claim in
U004 checkable rather than aspirational.

# Acceptance Criteria

- Every import produces a report: counts by note, what was mapped, what was
  carried verbatim into content, what was skipped and why.
- The report is stored with the import and can be read later.
- Nothing the mapping cannot place goes unaccounted for.
- **What Keep loses on its own is not reported as ours.** Hiding the
  checkboxes drops indentation and order (`F010`), and Keep does the same;
  reminders are not in the export at all (`U004`). Neither belongs in a
  report of what this import dropped.
- `T012` diffs against this report: whatever the diff contains must appear
  here, and the harness is what proves it does.

# Evidence

- U004
- F020 - the importer this reports on
- ADR-0020:23-44
- F017, F010 - the losses that are Keep's rather than the import's
