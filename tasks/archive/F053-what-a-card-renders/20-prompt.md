# Execution prompt — F053

Make the notes-list query return what a card renders, so no card reads or
parses a document while it builds.

Read `10-description.md` first. Its `Decisions` section settles where the
column lives and why the read model wraps `Note` rather than widening it.
Do not re-open them.

## Scope

- `frontend/lib/notes/data/documents_table.dart` — add `preview`
- `frontend/lib/notes/data/document_repository.dart` — write it in `store`
- `frontend/lib/notes/domain/note_list_item.dart` — new, `@freezed`
- `frontend/lib/notes/data/note_repository.dart` — `watchNotes` emits it
- `frontend/lib/notes/domain/note_service.dart` — the `watchNotes` passthrough
- `frontend/lib/notes/presentation/notes_list/notes_list_cubit.dart`,
  `notes_list_state.dart` — the list is `List<NoteListItem>`
- `frontend/lib/notes/presentation/notes_list/widgets/note_card.dart`
- `frontend/test/notes/note_document_test.dart`,
  `note_service_test.dart`, `notes_list_screen_test.dart`

Do not touch the trash (`watchTrash`, `trash_screen.dart`,
`trashed_note_card.dart`), `NoteSnapshot`, the record gateway, or any
payload format. No new dependency.

## What to build

1. **`preview` on `documents`**, a non-nullable `TextColumn` defaulting to
   the empty string. Leave `schemaVersion` at 1 and add no migration step —
   the comment at `app_database.dart:57-65` is the rule, and it still
   holds. Say in `50-result.md` that an existing developer database has to
   be cleared.

2. **`DocumentRepository.store` computes it.** It already receives the
   document map and already knows the column holds AppFlowy's JSON, so it
   builds the `Document`, calls `documentPlainTextPreview`, and writes both
   columns in the one `insertOnConflictUpdate`. Both callers
   (`note_service.dart:561` and `:637`, the local write and the remote
   apply) get it with no change of their own.

   Raise `documentPlainTextPreview`'s default `maxLength` from 100 to a
   figure that still fills ten lines in the widest column this app renders
   — a one-column list on a desktop window — and say in the doc comment
   that the number is a storage bound, not the visible one, which is the
   card's ten lines. Keep the trailing `…` it already appends on
   truncation.

3. **`NoteListItem`** — `@freezed`, `{required Note note, required String
   preview}`, in `notes/domain/`. Run `build_runner`.

4. **`watchNotes` emits `List<NoteListItem>`.** Add a `leftOuterJoin` on
   `documents` beside the existing label join and carry the preview through
   `_groupByNote`; a note with no document row gives `''`. The ordering,
   the archived filter and the trashed filter do not change.
   `watchTrash` keeps emitting `List<Note>`.

5. **The cubit and the state hold items.** `NotesListState.notes` becomes
   `List<NoteListItem>`; the label filter reads
   `item.note.labelIds`. Everything else about the cubit is unchanged.

6. **`NoteCard` takes the item.** Delete the `FutureBuilder`, the
   `context.read<NoteService>()`, the `jsonDecode`, the
   `appflowy_editor` import and the `provider` import; render
   `item.preview` in the `Text` that is already there, with the same
   `maxLines: 3` and ellipsis it has today — `F054` is what raises that to
   ten, because ten lines is only renderable once a card can be as tall as
   it needs. The card's public surface becomes
   `NoteListItem item` in place of `Note note`; keep every other
   parameter as it is — `F050` changes them, not this task.

## Tests

`package:checks`, fakes in the test file, VM tests in `package:test` and
widget tests through `testWithHarness`.

- `storing a document stores its preview` — VM, over `DocumentRepository`
- `editing a note replaces the stored preview` — VM, over `NoteService`
- `the notes list carries each note's preview` — VM, over
  `NoteRepository.watchNotes`; do **not** await a drift stream in a widget
  test (`frontend/CLAUDE.md`)
- `a note nobody has opened has an empty preview` — VM
- the existing `notes_list_screen_test.dart` cases keep passing, with
  whatever construction changes the new card signature forces

## Definition of done

```bash
cd frontend && fvm dart run build_runner build --delete-conflicting-outputs
cd frontend && fvm dart format .
cd frontend && fvm flutter analyze     # zero issues
cd frontend && fvm flutter test
```

Update `frontend/doc/architecture/persistence.md` with the new column and
`frontend/doc/architecture/editor.md` where it says the list reads note
state without touching document blobs — it now reads one derived string
that the document write produces.

Write `40-log.md` as you go and `50-result.md` at the end, with a
Conventional Commit proposal (`refactor(notes): ...`) and a follow-up
naming the trash's identical `FutureBuilder`. Do not commit and do not
push.
