# Make the editor read-only when its note is trashed on another device

# Abstract

A note open in the mobile editor and trashed on another device stays
editable: `readOnly` is a parameter only the trash screen sets. After
`F139` the note says it is trashed; the editor should read that.

# Context

```yaml
mobile/lib/notes/editor/:
  note_editor_screen.dart:38-41  readOnly: "[Note] carries no trashed
                                 field, so a trash screen passes true"
  open_note_editor.dart:74-77    the same; every edit gate reads it
  open_note_editor.dart:677-689  NoteChanged{Remote} -> a reconcile
  widgets/editor_bottom_bar.dart:143-165  Restore / Delete forever
mobile/lib/notes/list/notes_list_screen.dart:247  readOnly: isTrash
frontend/.../note_editor/note_editor_screen.dart:393-394:
  readOnly = frozen || session.note.trashedAt != null
```

`F139` (ready) adds `trashed_at` to `Note` and pins that a pulled trash
of an open note raises `NoteChanged{Remote}`. The old client derived
read-only from the note in place: no banner and no notice when it
flipped; the strip kept its shape with undo/redo hidden, the writing
controls greyed and answering "Notes in Trash cannot be edited." with
Restore, and the more sheet swapped for "Deleted X ago", Restore,
Delete forever (`note_actions_sheet.dart:120-140`).

The core accepts an edit to a trashed note (`account/notes.rs:283`),
so a keystroke sent before the lock lands in the trashed note.

The defaults for the forks (in-place lock, the parameter going, one
sentence at the transition, restore behaviour) are in `30-plan.md`
under "Open to veto".

# Goal

An open note trashed anywhere turns read-only in place, exactly as an
editor opened from the trash is; restored anywhere, it edits again.

# Acceptance Criteria

- The editor has no `readOnly` parameter: it refuses input until its
  first read, then follows the note's `trashedAt` on every read.
- A `NoteChanged{Remote}` whose re-read carries `trashedAt` locks the
  fields, drops the keyboard and shows the trash's bar and sheet; one
  whose re-read clears it unlocks them. Widget tests, each red first.
- An editor opened from the trash is locked from its first frame and
  shows the trash's bar once the note is read.
- A keystroke sent before the lock is answered and kept; one reported
  after it is neither sent nor left on screen.
- No comment or doc still calls read-only a parameter of the editor.
- `fvm dart format`, `fvm flutter analyze`, `fvm flutter test` clean.

# Evidence

- The lines above at `628429a`; `F139`'s Context; `ADR-0013`
