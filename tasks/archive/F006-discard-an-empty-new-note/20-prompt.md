# Execution Prompt

Migrated from the legacy roadmap. Read `10-description.md` first: this
prompt assumes its context and evidence and does not repeat them.

---

When the user backs out of a note created in this session that has neither a
title nor body text, put it in the trash and show a snackbar reading
`Empty note discarded`. Only notes created in this session - an existing note
the user emptied is an edit, not a discard. Labels, pinning and archiving are
not content, so they do not save a note from being discarded. Run the discard
before the commit on close, so the version taken carries the trashed stamp
rather than describing an empty live note. Test both cases. Run
`fvm flutter analyze` and `fvm flutter test`.
