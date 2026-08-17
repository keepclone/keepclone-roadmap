# ADR: Google Keep import and what lossless means

# Abstract

Decide the mapping before writing the importer

# Context

Takeout's Keep export carries per note: title, textContent or listContent
with per-item isChecked, labels, color, isPinned, isArchived, isTrashed,
annotations (web link previews), attachments, sharees, createdTimestampUsec
and userEditedTimestampUsec.

# Goal

Decide for each: mapped to a first-class field, carried in the document, or
reported as not imported - and state that nothing is dropped without the
user being told. Note what Takeout itself omits (reminders are not in the
export) so that gap is not mistaken for ours. prototype.md currently lists
Keep import as out of scope and changes in the same pass.

# Acceptance Criteria

- An ADR maps every field Takeout carries to a first-class field, to the
  document, or to the not-imported report.
- The ADR states that nothing is dropped without the user being told.
- What Takeout itself omits - reminders are not in the export - is named, so
  that gap is not mistaken for ours.
- doc/prototype.md's out-of-scope line changes in the same pass, as a
  product decision taken with the user rather than silently.

# Evidence

- prototype.md:54-56
- Google Takeout Keep JSON schema
- ADR rules in CLAUDE.md
