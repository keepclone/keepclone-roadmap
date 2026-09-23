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
  editor.rs:620-640      note_of reads Standing for pinned, archived only
  views.rs:91-108        Standing.trashed_at, from MetaKey::TrashedAt
account/notes.rs:283:    open_note ignores the trash, rightly: F120's
                         trash screen opens a trashed note read-only
```

The copy review opens a note by id from a notice, with no view behind
it, so the flag must come on the note. **A message change: bindings
regenerate, so it runs alone**, after `F130` and before `B075`. `F127`
and `B079` depend on it; `F127`'s plan names this shape and rejects an
atomic `KeepTheCopy` command.

# Goal

A shell holding an open note knows from the note whether it is trashed.

# Acceptance Criteria

- `Note` carries a documented `pub trashed: bool`, set in `note_of` from
  `Standing::of(note).trashed_at.is_some()`.
- Core tests, red first: trashed then opened answers `true`, restored
  `false`, trashed by a pulled change while open `true` on the next read.
- `core/doc/architecture/application-api.md` names the field; bindings
  regenerated (`flutter_rust_bridge_codegen generate`, `doc/toolbox.md`).
- Every Dart `Note(` in `mobile/test` gains the field; `mobile/lib`
  behaviour is unchanged.
- The core gate (fmt, clippy `-D warnings`, test) and the mobile gate
  (analyze, test) are clean.

# Evidence

- `F127`'s description, "What the core does not answer", and its plan's
  "The core task this depends on"; the lines above at `72033c8`
- `ADR-0013` - the trash whose state this reports
