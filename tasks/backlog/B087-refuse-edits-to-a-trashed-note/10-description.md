# Refuse an edit to a note that is in the trash

# Abstract

`Account::edit_note` runs any operation on an open note without reading
its trash stamp, so a trashed note takes whatever edit reaches it. Keep
offers no editing in the trash: a note is restored first.

# Context

```yaml
core/crates/keepclone-core/src/:
  account/notes.rs:327-341       edit_note: no MetaKey::TrashedAt check
  application/editor.rs:169-213  run(), rewind(): text, pictures, undo
  application/notes.rs:113-131   NoteNotInTrash: the stamp-read precedent
```

`F140` locks the editor; this is the core's half, so no shell and no
race writes into the trash (`F139` adds `trashed_at`). **A message
change: runs alone**, after `T068`. A remote edit merged under a trash
stays ADR-0013's. Open: do pictures, undo and redo refuse (default
yes)? Open: a pass imports the stamp before the shell hears
`NoteChanged`, so a keystroke sent in that gap is refused, which
changes F140's "answered and kept"; F140 must say so.

# Goal

An edit to a trashed note is refused by name, and nothing is written.

# Acceptance Criteria

- `Failure::NoteInTrash { note_id }`, documented, answers such an edit.
- Through `dispatch`, red first: an edit is refused for a note trashed
  here, and for one trashed elsewhere and pulled while open; restored,
  it applies.
- `application-api.md` names it and the in-flight case; bindings regenerated.

# Evidence

The lines above at `628429a`; `F140`'s Context names the gap.
