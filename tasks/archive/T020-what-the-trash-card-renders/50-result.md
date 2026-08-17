# Result — T020

## Commit

```text
refactor(notes): give the trash card what it renders

The trash query now joins `documents` and emits `NoteListItem`, the way
the notes list has since F053. `TrashedNoteCard` builds from the one
value it is handed instead of firing a `FutureBuilder` per build that
read the note's document out of SQLite, decoded it, built an AppFlowy
document and walked the tree for three lines of text.

It had grown worse rather than better: F053 raised the preview bound to
3000 characters so a stored preview could fill the list's ten lines, and
the trash card called it with that default to render three.

`NoteListItem` widens to what a card renders on either screen. Its doc
comment says so, and says that plain text is a deferral of the formatted
preview a card is meant to draw, so the next reader does not take it for
a settled answer.

Closes T020.
```

## Summary

Nothing in the trash path parses a document any more. `NoteRepository`
`watchTrash` runs through `_withLabelsAndPreview` and `_groupByListItem` —
the builders `F053` added beside it — so the preview reaches the card from
`documents.preview`, written once when the content was written, rather than
being derived per card per build.

Behaviour is unchanged: the ordering, the purge-requested exclusion, restore,
delete-forever, the banner and the empty state are all as they were, and the
grid keeps its fixed `mainAxisExtent: 220`.

## Changes

**The query and the read model**

- `notes/data/note_repository.dart` — `watchTrash` joins `documents` and
  emits `Stream<List<NoteListItem>>`. The `_withLabelsAndPreview` comment no
  longer names the trash as a query that must not have this join: the trash
  now reads the column, so re-running on a document write is correct there,
  and the editor's `watchNote` is the one that stays out.
- `notes/domain/note_list_item.dart` — the class doc widens to what a card
  renders on either screen, records that nothing geometric belongs on it, and
  says the plain-text `preview` is a deferral of the formatted preview a card
  is meant to draw.
- `notes/domain/note_service.dart` — passthrough signature.

**The screen**

- `trash_state.dart`, `trash_cubit.dart` — `List<NoteListItem>`; `notes` keeps
  its name, as the notes list's state did for the same change.
- `trash_screen.dart` — the item builder reads `item.note.id` and passes the
  item down.
- `widgets/trashed_note_card.dart` — takes the item. The `FutureBuilder`,
  `_previewOf` and six imports (`dart:convert`, `appflowy_editor`,
  `provider`, `note.dart`, `note_service.dart`, `document_text_preview.dart`)
  are gone. Its doc comment now says the two cards share a read model rather
  than "the same question asked of the same document", and says why the
  `Expanded` preview is allowed here and must not be copied to a card whose
  height the list predicts (ADR-0031).

## Tests

`fvm flutter test` — all green, 1036 tests. `fvm flutter analyze` — no
issues. `fvm dart format .` — nothing to change.

Three new:

- `note_service_test.dart` — **the trash carries each note's preview**, and
  **a trashed note nobody opened has an empty preview**. The second is the
  left-outer-join half, and it is the one that matters here: an inner join
  would drop the card rather than show it empty, and the trash is exactly
  where notes nobody ever opened end up.
- `trash_screen_test.dart` — **a trashed card shows its stored preview**.

They sit beside the existing preview tests rather than the trash tests, as
the plan proposed, because both need the `documentSaying` helper declared
below the trash ones and a Dart local function cannot be used above its
declaration.

The five existing `watchTrash` call sites read `item.note.id`
(`note_service_test.dart` ×2, `live_backend_sync_test.dart` ×3); the four
`.isEmpty()` assertions needed nothing.

## Documentation

- `frontend/doc/architecture/trash.md` — a new section on what a card here
  renders: the shared read model, the preview read rather than computed, the
  left outer join and the note nobody opened, and why the flexible preview is
  this screen's alone.
- `frontend/doc/architecture/notes-list.md` — "What this leaves for later"
  now leaves the trash's *layout*, not the trash.
- `frontend/doc/architecture/persistence.md`, `editor.md` — the preview is
  what a card renders on either screen, not only the list's.
- `frontend/doc/architecture/editor.md` — one sentence beside the
  `.distinct()` paragraph on why `watchNote` joins labels and not `documents`.
  It is what `trash.md` cites, and the reasoning existed only in a code
  comment.
- `frontend/doc/architecture.md` — the index row for `trash.md` names the
  section it gained.

No ADR is affected: the preview stays local, derived and off the wire, and
`documents.preview` predates this task. No schema change, so no migration and
no `golden_path_check.py` edit.

## Follow-up

- **The formatted preview.** `preview` is plain text because that is what
  `F053` stored. The end state is a card rendering the note's own relative
  styling — bold, italic, underline, headings, line breaks — at the card's
  size, truncated to ten lines on the list and three here. Sharing one read
  model is what makes that one change instead of two. Filed already; nothing
  here decides it.
- **The trash's layout.** The grid is still a fixed 220-pixel tile with its
  own card shape. Whether it gets a masonry is a question after `F054`, and
  the `Expanded` in the card is what would have to go with it.
