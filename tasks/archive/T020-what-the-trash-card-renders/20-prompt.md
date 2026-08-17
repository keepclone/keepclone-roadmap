# Prompt — T020

Give the trash what its card renders, the way `F053` gave it to the notes
list. Read `10-description.md` and `30-plan.md` first; the design question is
settled there and nothing in it is open.

## What to do

`NoteRepository.watchTrash` joins `documents` and emits `List<NoteListItem>`,
so `TrashedNoteCard` builds synchronously from one value and nothing in the
trash path parses a document. The read model is the existing one, reused —
not a new type, not a rename.

Follow the checklist in `30-plan.md` in order. It names every file, the
reason for each change and the doc comments that go stale.

## Boundaries

- **Behaviour does not change.** Ordering, the purge-requested exclusion,
  restore, delete-forever, the banner and the empty state stay exactly as
  they are.
- **The trash's layout is not in scope.** The grid keeps `mainAxisExtent:
  220`, the card keeps `maxLines: 3` and its `Expanded` preview. Whether the
  trash ever gets the masonry is a question after `F054`, not here.
- **Do not touch `_withLabels` or `watchNote`.** The editor's watch must not
  start re-running on document writes.
- **Do not remove `NoteService.loadDocumentJson`.** `EditorSession` is its
  real caller; the trash card was only borrowing it.
- No schema change, so no migration and no `golden_path_check.py` edit.

## Done means

```bash
cd frontend
fvm dart run build_runner build --delete-conflicting-outputs   # freezed state
fvm dart format .
fvm flutter analyze     # no issues
fvm flutter test        # all green
```

`grep -n "appflowy_editor\|FutureBuilder\|NoteService\|jsonDecode" \
lib/notes/presentation/trash/widgets/trashed_note_card.dart` returns nothing
(the cubit keeps its `NoteService`; the card is what has to lose it).

Then write `50-result.md` per `doc/roadmap/instructions.md`, and propose the
commit message rather than committing.
