# Result — F053

## Commit

```text
refactor(notes): give the notes list what a card renders

A card fired a FutureBuilder in build(), read its own note's document
through the context, parsed it and walked the tree for a preview -- one
query and one document parse per card, per build, on a list that rebuilds
whenever the sync status is republished. Derived data recomputed every
time anything about the screen moved.

The preview is now written where the document is written and read as a
column from then on, so a card builds from one value. That is also what
makes a card's height knowable before it is laid out, which is what F054
needs.

Closes F053.
```

## Summary

`documents` gained a `preview` column, derived by
`DocumentRepository.store` — the single write path for content, whether an
edit was made here or arrived from a sibling — so the preview cannot go
stale. `NoteRepository.watchNotes` joins it and emits `NoteListItem`, a read
model holding the note and what its card additionally shows. `NoteCard`
takes that item and reads nothing else.

The preview is local, derived data: not on `NoteSnapshot`, not on the wire,
and no payload format changed
(`doc/adr/0026-payload-format-versioning.md`).

## Changes

| File | Change |
| --- | --- |
| `notes/data/documents_table.dart` | `preview`, non-nullable, defaulted empty |
| `notes/data/document_repository.dart` | `store` derives and writes it; injectable `Logger` |
| `notes/domain/document_text_preview.dart` | `maxLength` 100 → 3000, documented as a storage bound |
| `notes/domain/note_list_item.dart` | new `@freezed` read model |
| `notes/data/note_repository.dart` | `_withLabelsAndPreview`, `_groupRows`, `watchNotes` emits items |
| `notes/domain/note_service.dart` | `watchNotes` passthrough signature |
| `notes/presentation/notes_list/notes_list_state.dart` | `List<NoteListItem>` |
| `notes/presentation/notes_list/notes_list_cubit.dart` | filter reads `item.note.labelIds` |
| `notes/presentation/notes_list/notes_list_screen.dart` | passes the item |
| `notes/presentation/notes_list/widgets/note_card.dart` | takes the item; `FutureBuilder`, `NoteService`, `jsonDecode`, `appflowy_editor` and `provider` gone |
| `tool/golden_path_check.py` | `check_document` asserts the stored preview |

### Two decisions the plan did not settle

**A document that cannot be read no longer refuses the write.** `store`
stores the content verbatim and derives the preview best-effort, logging a
warning and storing `''` when `Document.fromJson` throws. Letting it throw
was the first choice and was wrong: `RecordGateway.receive`'s contract is
that a domain unable to parse its own content raises `UnreadableRecord` so
the record is quarantined, and *anything else out of an apply is a failing
device and propagates* — so one malformed remote document would have failed
the sync pass. Raising the right exception instead would mean deciding sync
semantics inside a table repository. The blob is the note; the preview is a
convenience over it.

**The `documents` join is a second query builder, not an addition to
`_withLabels`.** That helper is shared with `watchTrash` and `watchNote`,
and drift re-runs a watched query whenever a table it reads changes.
`documents` is written on every editor transaction, so folding the join in
would make an open editor's `watchNote` re-run per keystroke for a column
it never reads.

## Tests

`cd frontend && fvm flutter test` — **901 passed, 0 failed.**
`fvm flutter analyze` — **No issues found.** `fvm dart format .` — clean.

Added:

* `storing a document stores its preview` (VM)
* `editing a note replaces the stored preview` (VM)
* `a document that cannot be read is stored without a preview` (VM)
* `the notes list carries each note's preview` (VM)
* `a note nobody has opened has an empty preview` (VM)
* `a note from another device arrives with its preview` (VM) — the
  remote-apply path asserted rather than left to construction, because its
  failure is silent
* `a card shows its note's stored preview` (widget) — nothing previously
  asserted that the card renders the preview at all

Changed: the `watchNotes` call sites in `note_service_test.dart` and
`live_backend_sync_test.dart` read `i.note.id` where they read `n.id`.
`notes_list_screen_test.dart` needed no construction change — it drives the
real screen, so its items come out of the query.

## Documentation

* `frontend/doc/architecture/persistence.md` — the column, and why it is
  derived, local and cannot go stale
* `frontend/doc/architecture/editor.md` — the list no longer claims never to
  cross to the document side; it reads one derived string that the document
  write produced, and why it has to be that way round
* `frontend/tool/golden_path_check.py` — the on-device check reads the new
  column, per the standing rule in `frontend/CLAUDE.md`

## An existing developer database has to be cleared

`schemaVersion` stays at 1 and no migration step was added, per the standing
rule in `app_database.dart:57-65`: there is no installation worth migrating,
and the schema reads as a design rather than as its own history. A developer
holding a database from before this change must clear the app's data — on
Android, *App info → Storage → Clear data*; on Linux, delete
`keepclone.sqlite` from the application support directory. Nothing else
happens on the old schema: SQLite reports the missing column and every
document query fails.

## Follow-up

**The trash has the identical `FutureBuilder`** — now
[`T020`](../T020-what-the-trash-card-renders/10-description.md).
`TrashedNoteCard` (`trashed_note_card.dart:56`) still reads
`NoteService.loadDocumentJson` per card and parses the document in `build()`,
and `watchTrash` still emits `List<Note>`. The change would be small — the
column is already written for every document, so the trash only needs the
join and a read model of its own — but it was deliberately left out of scope:
the trash keeps its own card and its own fixed-extent grid through `F050` and
`F054`, and doing it here would mean touching a screen none of this
milestone's list work touches.

`T020` is in the backlog, in `v1` directly after `F054`, so the trash follows
once that task has settled what a card is. It carries one thing this task
made slightly worse rather than better: the trash card calls
`documentPlainTextPreview` with its default, so raising that default to 3000
means it now builds a string up to thirty times longer than the three lines
it renders. The task's own open question is whether the trash reuses
`NoteListItem` or gets a read model of its own.

**The card still shows three lines.** `maxLines: 3` is unchanged, because
ten lines is only renderable once a card can be as tall as it needs. `F054`
raises it, and the stored preview is already long enough to fill them.
