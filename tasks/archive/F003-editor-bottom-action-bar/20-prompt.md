# Execution Prompt

Migrated from the legacy roadmap. Read `10-description.md` first: this
prompt assumes its context and evidence and does not repeat them.

---

Build the editor bottom action bar from this row's description, left to
right: plus (bottom sheet: take photo, add image, drawing, recording,
checkboxes - each opening a plain not-yet-implemented dialog), colour
palette (sheet, placeholder until F014), undo and redo shown only when
history exists, and more (sheet titled with the last edit time, offering
search in note, delete, copy, send, labels). Wire only what exists today:
labels opens the existing label screen; delete stays inert until F007. Keep
the placeholders, they are intentional. Follow frontend/CLAUDE.md - small
private widget classes, not helper methods returning widgets. Run `fvm
flutter analyze` and `fvm flutter test`.
