# Plan — T020

## Analysis

`F053` built every piece this needs and stopped at the trash's door.
`documents.preview` is written by `DocumentRepository.store` for every
document this device holds, `_withLabelsAndPreview` and `_groupByListItem`
already exist beside `watchTrash`, and `NoteListItem` is the value they
produce. The trash needs the join and the type, and nothing else.

Two things are worth knowing before touching the query.

**The `_withLabelsAndPreview` doc comment names the trash as a query that
must not have this join** (`note_repository.dart:365-376`): drift re-runs a
watched query on any write to a table it reads, and `documents` is written on
every editor transaction. That reasoning does not survive this task — the
trash now *reads* the column, so re-running is the correct behaviour, and it
is barely reachable anyway: a trashed note opens read-only, so no keystroke
writes a document while the trash is on screen, and the writes that do reach
it are a sibling's edit arriving over sync, which should move the preview.
The comment has to say the trash is in and the editor's `watchNote` is out,
or the next reader will take it as a rule this change broke.

**`Note` leaves three trash files, but stays in the domain.** The card, the
state and the cubit hold `NoteListItem`; the service's `restore` and
`deleteForever` still take an id, and nothing about the note entity changes.

## Implementation strategy

Bottom up, one type change carried through the layer above it. Every step
compiles except for its callers, which the next step fixes, so the analyzer
is the checklist.

### Files to modify

| File | Change |
| --- | --- |
| `notes/data/note_repository.dart` | `watchTrash` → `_withLabelsAndPreview(...).watch().map(_groupByListItem)`, returning `Stream<List<NoteListItem>>`; correct the `_withLabelsAndPreview` comment |
| `notes/domain/note_list_item.dart` | class doc widens to what a card renders on *either* screen, and records that the plain-text `preview` is a deferral |
| `notes/domain/note_service.dart:132` | passthrough signature |
| `notes/presentation/trash/trash_state.dart` | `List<NoteListItem> notes`; import `note_list_item.dart` instead of `note.dart` |
| `notes/presentation/trash/trash_cubit.dart` | subscription and `_onNotes` take `List<NoteListItem>`; same import swap |
| `notes/presentation/trash/trash_screen.dart` | `itemBuilder` reads `item.note.id` and passes `item:` |
| `notes/presentation/trash/widgets/trashed_note_card.dart` | takes `NoteListItem`; `FutureBuilder`, `_previewOf`, `dart:convert`, `appflowy_editor`, `provider`, `NoteService` and `document_text_preview` all go |
| `test/notes/note_service_test.dart` | two new VM tests; three call sites read `item.note.id` |
| `test/notes/trash_screen_test.dart` | one widget test: the card shows the stored preview |
| `test/integration/live_backend_sync_test.dart` | three call sites read `item.note.id` |

The card keeps its shape: `Expanded(child: Text(item.preview, maxLines: 3,
overflow: TextOverflow.ellipsis, style: ...bodyMedium))`. The `Expanded`
stays — the trash grid is still a fixed 220-pixel tile, and this task does
not touch that.

**That is worth a line in the card's doc comment**, because the same widget
is a defect one screen over. A card whose height is *predicted* can carry
nothing flexible on its vertical axis, or the prediction is silently wrong
and the cards draw on top of each other
(`doc/adr/0031-the-notes-list-computes-its-own-layout.md`, and the note on
`NoteCard` saying so). The `Expanded` here is what a fixed tile buys, and it
is what the trash gives back on the day it gets a masonry — so the comment
says which of the two this card is, rather than leaving the next reader to
copy it across.

`state.notes` keeps its name, as `notes_list_state.dart` did for the same
change. The field's doc comment gains a line saying an item is a note and its
preview.

## Task checklist

1. `watchTrash` joins and emits `NoteListItem`; fix the
   `_withLabelsAndPreview` comment.
2. `NoteService.watchTrash` signature.
3. `TrashState.notes` type and import.
4. `TrashCubit` subscription, handler and import.
5. `TrashScreen.itemBuilder` — `item.note.id`, `item: item`.
6. `TrashedNoteCard` — take the item, delete the `FutureBuilder` and
   `_previewOf`, drop the six imports, rewrite the class doc: what the two
   cards share is now the read model, not "the same question asked of the
   same document". Say why the `Expanded` is allowed here, per above.
7. `NoteListItem` — widen the class doc to what a card renders on either
   screen, and add the sentence `10-description.md` asks for: the plain-text
   `preview` is a deferral, and the card is meant to render the note's own
   formatting at its own size. The value itself does not change.
8. `fvm dart run build_runner build --delete-conflicting-outputs` — the
   freezed state changed.
9. Fix the five `watchTrash` call sites in the two test files
   (`note_service_test.dart:111,546`, `live_backend_sync_test.dart:324,380,424`
   — the `.isEmpty()` checks need nothing).
10. Add the tests below.
11. Docs (below).
12. `fvm dart format .`, `fvm flutter analyze`, `fvm flutter test`.

## Tests

VM, in `note_service_test.dart` beside the existing trash tests. Write
content with `service.recordTransaction(noteId:, documentJson:)`, which is
how `F053`'s tests produced a preview:

* **`the trash carries each note's preview`** — create, write a document,
  trash, assert `item.preview`.
* **`a trashed note nobody opened has an empty preview`** — create, trash,
  assert `''`. This is the left-outer-join half, and its failure mode is a
  dropped card rather than a missing string.

Widget, in `trash_screen_test.dart`: **`a trashed card shows its stored
preview`**, mirroring `notes_list_screen_test.dart:40`. It also stands as the
regression for the `FutureBuilder` being gone — the text is there on the
first frame.

## Documentation

* `frontend/doc/architecture/trash.md` — a short paragraph: the card builds
  from `NoteListItem`, the preview is read from `documents.preview` rather
  than computed, and the trash query joins `documents` while the editor's
  `watchNote` deliberately does not.
* `frontend/doc/architecture/notes-list.md:125-127` — "What this leaves for
  later" still lists the trash. Narrow it: the read model is shared as of
  this task; what is left there is the masonry layout.
* `frontend/doc/architecture/persistence.md:27-39` — "It exists so the notes
  list can render a card out of one query row" is now the list *and* the
  trash.
* `frontend/doc/architecture/editor.md:23-33` — same, where it says the list
  reads the one string that crossed the line.

No ADR is affected: the preview stays local, derived and off the wire, and
`documents.preview` predates this task.

## Risks

* **Low.** The mechanism is proven by `F053` and the shapes match exactly.
* **The one thing that can silently break is the empty-preview case.** A join
  written as an inner join drops every trashed note nobody ever opened, and
  the trash is where old notes go, so the screen would look plausible and be
  wrong. Reusing `_withLabelsAndPreview` unchanged is what avoids it, and the
  second VM test is what proves it.
* **A developer database from before `F053` still has no `preview` column**;
  that clearing was already required by `F053` and is not new here.
