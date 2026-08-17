# Plan — F053

# Analysis

There is exactly one write path for document content:
`DocumentRepository.store`, called from `NoteService` twice — once for a
local edit (`note_service.dart:561`) and once when a remote note is
applied (`:637`). That single choke point is what makes a stored preview
safe: there is no way to change content without passing through the code
that recomputes it, so the column cannot go stale.

The read side is equally narrow. `watchNotes` already builds a joined
query through `_withLabels` and reassembles rows in `_groupByNote`, so
carrying one more column is a join and a field, not a new query. The
`documents` join is a left outer join because a note nobody has opened
has no row — which is also the empty-preview case the card renders today.

Three things were checked rather than assumed:

- **`store` has what it needs.** It takes `documentJson` as a map and
  already encodes it, so building a `Document` for the preview costs one
  `Document.fromJson` on a write — the same parse the card does today on
  every build, moved to the one place it is not repeated.
- **Nothing else reads `NotesListState.notes` as `List<Note>`.** The
  screen's `itemBuilder` and the label filter in
  `NotesListCubit._emitVisibleNotes` are the two call sites.
- **`watchTrash` is a separate query** on the same builder, so it can keep
  its shape while `watchNotes` changes.

# Implementation Strategy

Bottom up, because each step is testable before the one above it exists:
column, then the write, then the read model, then the query, then the
state, then the card. The card is last and is the smallest change — it
loses code rather than gaining it.

`build_runner` runs twice: once after the table change, once after
`NoteListItem`. Doing both before touching Dart that references the
generated names avoids a build with two unrelated failures in it.

# Files to Modify

| File | Change |
| --- | --- |
| `notes/data/documents_table.dart` | `preview` column, defaulted empty |
| `notes/data/document_repository.dart` | compute and write the preview in `store` |
| `notes/domain/note_list_item.dart` | new `@freezed` read model |
| `notes/data/note_repository.dart` | `watchNotes` joins `documents`, emits items |
| `notes/domain/note_service.dart` | passthrough signature |
| `notes/presentation/notes_list/notes_list_state.dart` | `List<NoteListItem>` |
| `notes/presentation/notes_list/notes_list_cubit.dart` | filter reads `item.note` |
| `notes/presentation/notes_list/widgets/note_card.dart` | takes the item; `FutureBuilder` deleted |
| `test/notes/note_document_test.dart` | preview stored and replaced |
| `test/notes/note_service_test.dart` | preview after a remote apply |
| `test/notes/notes_list_screen_test.dart` | construction changes only |
| `frontend/doc/architecture/persistence.md`, `architecture/editor.md` | the column, and what the list now reads |

# Task Checklist

1. Add the column, leave `schemaVersion` alone, run `build_runner`.
2. Compute the preview in `DocumentRepository.store`; VM test it.
3. Add `NoteListItem`, run `build_runner`.
4. Join `documents` into `watchNotes`; VM test the emitted preview and the
   empty case.
5. Move `NotesListState` and the cubit to items.
6. Strip the `FutureBuilder` out of `NoteCard`.
7. Format, analyze clean, whole suite green.
8. Update the two architecture pages; write `50-result.md`.

# Risks

- **The remote-apply path is the one that gets forgotten.** It writes the
  document through the same `store`, so it is covered by construction —
  but assert it, because the failure mode is silent: a synced note would
  show an empty preview and nothing would look broken until `F054` gave it
  the wrong height.
- **A widget test that awaits a drift stream deadlocks** against the fake
  clock (`frontend/CLAUDE.md`, `doc/architecture/testing.md`). The query
  assertions are VM tests for that reason.
- **`Document.fromJson` on the write path** adds a parse to every document
  save. It is one parse per save against one per card per rebuild, so the
  direction is right, but keep it inside `store` rather than in a caller,
  or the cost multiplies again.
- **The empty preview is load-bearing later.** `F054` derives a card's
  height from this string; an accidental null-to-`'null'` or an untrimmed
  newline becomes a layout defect two tasks away, not a text defect here.
