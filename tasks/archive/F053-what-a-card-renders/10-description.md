# Give the notes list what a card renders

# Abstract

Every card reads and parses its own note's document while it builds

# Context

`NoteCard` fires a `FutureBuilder` in `build()`
(`note_card.dart:86-98`): it reaches for `NoteService` through the
context, loads that note's document JSON, `jsonDecode`s it, builds an
AppFlowy `Document` from it, and walks the tree to produce a
100-character preview. One SQLite read and one document parse per card,
per build — and the list rebuilds on every sync-status publish, because
`_NotesBody` wraps the grid in a `ValueListenableBuilder<SyncStatus>`
(`notes_list_screen.dart:225`).

Two things are wrong with that, and only one of them is performance.

**A card cannot say how tall it is.** Its text arrives one frame later
than the widget, so nothing outside the card can know its height before
it is laid out. `F054` lays the list out from heights it computes ahead
of layout — that is the decision the user took on 2026-08-15 — and it
cannot be built on a card whose content is still in flight.

**The list does work proportional to the account on every rebuild.**
`documentPlainTextPreview` is cheap; `Document.fromJson` over a real note
is not, and neither is a query per card. The result is derived data that
changes only when the document is written, recomputed every time anything
about the screen changes.

The preview is written once, where the document is written, and read as a
column from then on. That is the whole task.

# Goal

The notes-list query returns everything a card renders, so a card builds
synchronously from one value and nothing in the list path parses a
document.

# Acceptance Criteria

- A read model — `NoteListItem`, carrying the `Note` and its preview
  text — is what `NoteRepository.watchNotes` emits, and what the cubit
  puts in `NotesListState`.
- The preview is computed where the document is stored, and stored beside
  it: a `preview` column on `documents`, written by the same call that
  writes `contentJson`. It is never computed for display.
- The preview is **local, derived data**: it is not on `NoteSnapshot`, not
  on the wire, and adding it changes no payload format
  (`doc/adr/0026-payload-format-versioning.md`).
- A note arriving from another device gets its preview on the same path —
  applying a remote note stores the document, so it stores the preview.
- `NoteCard` takes a `NoteListItem`. It no longer reads `NoteService` from
  the context, holds no `FutureBuilder`, and imports nothing from
  `appflowy_editor`.
- The stored preview carries enough text to fill the card's ten rendered
  lines at any width this app renders at, so the **visual** limit is the
  card's and not this column's. `documentPlainTextPreview`'s
  `maxLength` rises from 100 accordingly, and it stays the one place that
  rule lives. It keeps appending its `…` when it truncates: the card must
  be able to say "there is more" whether the text ran out of lines or ran
  out of column.
- A note nobody has opened has no document row and renders an empty
  preview, exactly as today.
- Covered by VM tests: storing a document stores its preview; editing a
  note updates it; `watchNotes` emits it; a note with no document emits an
  empty one.
- `schemaVersion` stays at 1 and no migration step is added, per the
  standing rule in `app_database.dart:57-65`: there is no installation
  worth migrating, and the schema reads as a design rather than as its own
  history. A developer holding an old database clears the app's data, and
  `50-result.md` says so.

## Not in scope: the trash

`TrashedNoteCard` has the same `FutureBuilder` (`trashed_note_card.dart:55`)
and `watchTrash` runs through the same query builder, so the change would
be small there. It is still left out: the trash keeps its own card and its
own fixed-extent grid through `F050` and `F054`, and moving it here would
mean touching a screen none of this milestone's list work touches. The
executor records it in `50-result.md` as a follow-up.

# Evidence

- `frontend/lib/notes/presentation/notes_list/widgets/note_card.dart:86-98`
  — the per-card `FutureBuilder`, the `jsonDecode`, the `Document.fromJson`
- `frontend/lib/notes/presentation/notes_list/notes_list_screen.dart:225`
  — the `ValueListenableBuilder` the whole grid rebuilds under
- `frontend/lib/notes/data/document_repository.dart:44-66` — `store`, the
  one place a document is written
- `frontend/lib/notes/data/note_repository.dart:24-41` — `watchNotes`,
  which already joins the label relation and can join one more table
- `frontend/lib/notes/domain/document_text_preview.dart:7` — the cap that
  stays where it is
- `doc/roadmap/tasks/F054-masonry-notes-list/` — what needs the heights
  this makes computable

# Decisions

## The column goes on `documents`, not on `notes`

The preview is document-domain data. `notes` is note state and is written
by note operations; `documents` is content and is written by exactly one
call. Putting the column there means the preview cannot go stale — there
is no write path that updates content without passing through it — and it
keeps `NoteRepository` free of a column it would have to remember to
maintain. The cost is one `leftOuterJoin` in `watchNotes`, next to the
join that is already there.

## A read model beside `Note`, not a wider `Note`

`Note` is the note domain's entity and crosses into the editor, the sync
gateway and the snapshot. A preview on it would be a presentation concern
carried through all of them, and a field that is meaningless in every
context except one screen. `NoteListItem` is the list's read model: it
holds the note and what the card additionally shows. `F054` computes a
card's height from it, and derived additions the card needs later — the
thumbnail dimensions `F015` will want, for instance — land on it rather
than on `Note`. State that genuinely belongs to a note, such as `F014`'s
colour, still goes on the note row and travels in its payload.
