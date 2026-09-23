# Make the editor read-only when its note is trashed on another device

# Abstract

A note open in the mobile editor and trashed on another device stays
editable: `readOnly` is a parameter the trash screen sets.

# Context

```yaml
mobile/lib/notes/editor/:
  note_editor_screen.dart:38-41  readOnly: "[Note] carries no trashed
                                 field, so a trash screen passes true"
  open_note_editor.dart:74-77, :677-689  the same; re-reads on Remote
  widgets/editor_bottom_bar.dart:143-165  Restore sheet when readOnly
frontend/.../note_editor/note_editor_screen.dart:393-394:
  readOnly = frozen || session.note.trashedAt != null
```

`F139` (ready) adds `trashed_at` to `Note` and pins the remote-trash
event, leaving the editor's reaction here: read-only can come from the
note the editor re-reads, and a restore elsewhere lifts it.

Open: a keystroke sent before the pulled trash lands is accepted (the
core's `open_note` ignores the trash, `account/notes.rs:283`) — keep or
drop what is armed? Does the editor say it happened, or only turn
read-only (Keep's behaviour unchecked)? Does the trash screen's
`readOnly: true` stay, or the derivation replace it?

# Goal

An open note trashed anywhere turns read-only in place; restored, not.

# Acceptance Criteria

- `readOnly` follows the open note's `trashedAt`; every control
  switches with it, as on the trash screen.
- A widget test, red first: a `NoteChanged{Remote}` re-read carrying
  `trashedAt` refuses a keystroke and offers Restore; restored, edits.
- No comment or doc still calls it a parameter (`editor.md:546`).
- `fvm dart format`, `fvm flutter analyze`, `fvm flutter test` clean.

# Evidence

- The lines above at `8b8dcf1`; `F139`'s Context; `ADR-0013`
