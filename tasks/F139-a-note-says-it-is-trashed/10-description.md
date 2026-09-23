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

**The sync screen's too-large list rides the same regeneration.**
`F135`'s preparation found it needs, per note, how many of its pictures
the account refused, and no trashed notes: the trash is read-only, and a
restore brings the card back. The shell cannot read either itself — a
`Note` read per id opens a session an open editor may share. The core
knows both, so the lead folded the shape in here rather than regenerate
twice:

```yaml
core/crates/keepclone-core/src/application/:
  messages.rs:1043   Status.notes_with_pictures_too_large: Vec<String>,
                     as F125 landed it
  status.rs:107      filled from account.notes_with_refused_attachments
account/attachments.rs:223-242: every note naming a refused hash, trashed
                     ones included (notes() lists them), ids only
```

An editor holding a note that is trashed elsewhere hears `NoteChanged`,
re-reads, and stays editable: `readOnly` is a parameter the trash screen
sets. Making the editor react (the old client derived read-only from
the note's `trashedAt`) is a mobile follow-up; this task proves the
core's half.

# Goal

A shell holding an open note knows from the note whether it is trashed,
and is told when that changes on another device. The status names
each live note holding a picture too large for the account, with how
many of its pictures that is.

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
- `Status.notes_with_pictures_too_large` is a `Vec` of documented
  entries `{ note_id: String, picture_count: u32 }`, in note-id order,
  empty while there are none; a trashed note is left out. A core test
  through `dispatch`, red first: a status with one trashed and one live
  note each holding a refused picture (the live one two) lists only the
  live note, with count 2. `application-api.md` and `attachments.md`
  say the entry shape and why trashed notes are absent.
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
- `F135`'s `30-plan.md`, V2 and V3 - the entries and the trashed rule it
  reads; `ADR-0032` - the list stays off the health axis
