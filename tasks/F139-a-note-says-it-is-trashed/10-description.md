# Say on a note whether it is in the trash

# Abstract

The core's `Note` reply carries no trashed flag while `Label` does, so a
note trashed on another device opens and reads exactly like a live one,
and the copy review cannot tell that its original is in the trash.

# Context

```yaml
core/crates/keepclone-core/src/application/:
  messages.rs:104, :115  OpenNote and Note answer any note, trashed or not
  messages.rs:1205       struct Note: pinned, archived - no trashed
  messages.rs:1371       struct Label: `trashed: bool` - the precedent
  editor.rs:616-640      note_of reads Standing for pinned, archived only
  views.rs:91-108        Standing.trashed_at, from MetaKey::TrashedAt
account/notes.rs:283:    open_note ignores the trash, rightly: F120's
                         trash screen opens a trashed note read-only
account/notes.rs:368-400: refresh_open_notes records an open note as
                         changed whenever a pulled delta applies; the
                         trash stamp is a register in the document, so a
                         remote trash raises NoteChanged{Remote} - and
                         the Note read after it says nothing of it
```

The copy review opens a note by id from a notice, with no view behind
it, so the flag must come on the note. **A card needs none**: a card is
answered by a view, and the filter already decides it (`Trash` admits
only trashed notes, every other filter none). **A message change:
bindings regenerate, so it runs alone**, after `F130` and before `B075`.
`F127` and `B079` depend on it; `F127`'s plan names this shape and
rejects an atomic `KeepTheCopy` command.

An editor holding a note that is trashed elsewhere hears `NoteChanged`,
re-reads, and stays editable: `readOnly` is a parameter the trash screen
sets. Making the editor react (the old client derived read-only from
the note's `trashedAt`) is a mobile follow-up; this task proves the
core's half.

# Goal

A shell holding an open note knows from the note whether it is trashed,
and is told when that changes on another device.

# Acceptance Criteria

- `Note` carries a documented `pub trashed_at: Option<i64>`, set in
  `note_of` from `Standing::of(note).trashed_at` (the seconds, so a
  shell can also say "Deleted 2 days ago" as the old client did);
  `Card` is unchanged.
- Core tests through `dispatch`, red first: a trashed note opened
  answers `trashed: true`; restored, `false`; trashed on the other
  device while open, the pass raises `NoteChanged { Remote }` for it and
  the next `Note` answers `true`.
- `core/doc/architecture/application-api.md` names the field and the
  event; `fixtures/golden-path.json` carries it; bindings regenerated
  (`doc/toolbox.md`), with no bare-name collision.
- Every Dart `Note(` in `mobile/test` (five, in four files) gains the
  field. `mobile/lib` behaviour is unchanged; the five places saying
  `Note` has no trashed field (two comments in `mobile/lib/notes/editor`,
  three in `mobile/doc`) no longer say it.
- The core gate (fmt, clippy `-D warnings`, test) and the mobile gate
  (format, analyze, test) are clean.

# Evidence

- `F127`'s description, "What the core does not answer", and its plan's
  "The core task this depends on"; `B079`; the lines above at `2054129`
- `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart:393`
  - the old editor's read-only came from the note's own `trashedAt`
- `ADR-0013` - the trash whose state this reports
