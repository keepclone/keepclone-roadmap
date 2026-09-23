# Result — F139

## Commit

```text
feat(notes): say on a note whether it is in the trash, and since when

A note opened by id had no way to say it was trashed: Note carried
pinned and archived but not the trash stamp, so a note trashed on
another device read exactly like a live one, and the copy review could
not tell its original was in the trash. Note answers trashed_at, the
seconds from the note's own stamp; a pulled trash of an open note is a
NoteChanged { Remote }, which a test now pins.

The status's too-large list named bare ids, trashed notes included,
with no count for the sync screen to say. It lists entries of note id
and picture count, live notes only, in the same regeneration.

Closes F139
```

## Summary

- `Note.trashed_at: Option<i64>`, set in `note_of` from `Standing`;
  `Card` untouched. A trash elsewhere while open was already raised as
  `NoteChanged { Remote }` by `refresh_open_notes`; it is now tested.
- `Status.notes_with_pictures_too_large: Vec<NoteWithPicturesTooLarge
  { note_id, picture_count: u32 }>`, note-id order, trashed notes left
  out; the blob-table probe before any note decode is kept.
- Bindings regenerated; the shell's behaviour is unchanged.

## Changes

```yaml
core:
  src/application/messages.rs:  Note.trashed_at; NoteWithPicturesTooLarge;
                                Status's list typed as entries
  src/application/editor.rs:    note_of copies standing.trashed_at
  src/application/status.rs:    maps the account's pairs to entries
  src/application.rs:           exports the entry type
  src/account/attachments.rs:   notes_with_refused_attachments answers
                                RefusedPictures, live notes only
  tests/application_editor.rs:  five trash tests: opened, restored, edited
                                after the trash, trashed again, trashed elsewhere
  tests/application_sync.rs:    the trashed-and-live test; a delivered
                                picture left out of the count; :689 as an entry
  fixtures/golden-path.json:    "trashedAt": null on the note read
bindings (generated only):
  core/bindings/flutter/src/frb_generated.rs
  mobile/packages/keepclone_core/lib/src/rust/frb_generated{,.io,.web}.dart
  mobile/packages/keepclone_core/lib/src/rust/third_party/keepclone_core/application/messages.dart
mobile:
  test/notes/editor/note_fixture.dart:  noteOfLines takes trashedAt
  test/notes/list/trash_view_test.dart: both literals stamped
  test/support/golden_path.dart:        decodes trashedAt
  test/sync/status_fixture.dart:        entries list; aNote trashedAt null
  lib/notes/editor/open_note_editor.dart, note_editor_screen.dart:
                                        the readOnly comments only
docs:
  core/doc/architecture/application-api.md: the field and why on Note,
    the remote-trash event, the entry shape and why trashed notes are out
  core/doc/architecture/attachments.md: the query's shape, the list's rule
  mobile/doc/architecture/editor.md, notes-list.md,
  mobile/doc/slices/editor/editor.md:   the readOnly claim
```

## Tests

```yaml
cargo fmt --check:                 clean
cargo clippy --all-targets -D warnings: clean
cargo test:                        75 binaries ok, 983 passed (on eade356)
generator twice:                   no collision; status unchanged by run 2
mobile fvm dart format .:          0 changed
mobile fvm flutter analyze:        no issues
mobile fvm flutter test:           1131 passed (on eade356; this change adds no Dart test)
keepclone_core analyze / format:   no issues / 0 changed
```

Each load-bearing test was seen red under the plan's mutation;
`40-log.md` has the table.

## Documentation

Updated as above. `readOnly` stays the opener's parameter; the reworded
claims say it is not derived from `trashedAt`, which F140 changes.

## Follow-up

- F140 (already filed): the editor reacting to `trashedAt`.
- F135 reads the entries by the names landed here.
