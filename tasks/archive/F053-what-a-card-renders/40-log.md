# Execution log — F053

## 2026-08-15 — agent — context read, branch cut

Read `10-description.md`, `20-prompt.md`, `30-plan.md`, `schema.yml`,
`instructions.md`, and the code the plan names: `documents_table.dart`,
`document_repository.dart`, `note_repository.dart`, `note_service.dart`,
`document_text_preview.dart`, `note_card.dart`, `notes_list_cubit.dart`,
`notes_list_state.dart`, `notes_list_screen.dart`, `app_database.dart`.

No dependencies (`depends_on: []`), so nothing gates the start. Branch
`refactor/F053-what-a-card-renders` cut off `main` at `fbaefc9`. Status
moved `ready → in-progress`.

**What the reading confirmed.** The plan's three checks hold:
`DocumentRepository.store` is the only write path for content and has
both callers inside `NoteService` (`_writeWholeNote` for a remote apply,
`recordTransaction` for a local edit); `NotesListState.notes` is read in
exactly two places (`_NotesBody.itemBuilder` and
`NotesListCubit._emitVisibleNotes`); `watchTrash` shares only the private
`_withLabels` and `_groupByNote` helpers, so it can keep its shape.

**One thing the plan did not settle: what a malformed document does in
`store`.** `Document.fromJson` throws on a map it cannot read. Every
existing caller lets it — `EditorSession.open`, `NoteCard`,
`TrashedNoteCard` — so the preview computation is left unguarded too. It
also moves the failure to a better place: a remote record whose document
cannot be read now fails while it is being applied, which is what the
quarantine is for (`doc/adr/0024-unapplicable-records-are-quarantined.md`),
rather than landing and breaking the card that renders it.

Next: the `preview` column and `build_runner`.

## 2026-08-15 — agent — the column, and the bound

`preview` added to `Documents` as `text().withDefault(const Constant(''))`.
Defaulted rather than plain, so the column is non-nullable without every
existing `DocumentsCompanion.insert` having to name it. `schemaVersion`
left at 1, per `app_database.dart:57-65`.

`documentPlainTextPreview`'s default `maxLength` raised 100 → 3000, and the
doc comment now says the number is a storage bound rather than the visible
one. The derivation: at `bodyMedium` — 14 logical pixels, so roughly seven
per character — ten lines of a single-column card on a maximised 1920-wide
desktop window come to about 2700 characters. 3000 covers that with room
left over, and the `…` still says there is more either way.

## 2026-08-15 — agent — reversed the decision about a malformed document

The entry above said `store` would let `Document.fromJson` throw. That was
wrong, and reading `RecordGateway.receive` is what showed it: its contract
is that a domain which cannot parse its own content throws
`UnreadableRecord` so the record is quarantined, and that **"anything else
out of an apply is a failing device and propagates"**. An `AssertionError`
out of `Document.fromJson` is the second thing, not the first — so one
malformed remote document would have failed the sync pass rather than being
held.

Throwing the right exception instead would mean deciding sync semantics
from a table repository, which is neither this task's scope nor this
layer's business. So `store` now stores the content verbatim whatever
happens, and derives the preview best-effort: unreadable gives `''` and a
logged warning. The blob is the note; the preview is a convenience over it,
and this layer is not the place content becomes invalid.

`test/notes/note_service_test.dart:445` is the evidence that this was
already the repository's contract — it applies a remote note whose document
is the string `'content'` and asserts the blob lands verbatim. Under the
first decision that test would have had to change.

`DocumentRepository` gained an injectable `Logger`, defaulted the way
`SnapshotQueue` and `EditorSession` do theirs.

## 2026-08-15 — agent — the read model and the query

`NoteListItem` added under `notes/domain/`, `@freezed`, holding the note and
its preview. `watchNotes` now emits it.

**The `documents` join is not on `_withLabels`.** The prompt said to put it
beside the existing label join, and `_withLabels` is where that join lives —
but it is shared with `watchTrash` and `watchNote`, and drift re-runs a
watched query whenever a table it reads changes. `documents` is written on
every editor transaction, so folding it in would make the open editor's
`watchNote` re-run per keystroke for a column it never reads. A second
builder, `_withLabelsAndPreview`, wraps `_withLabels` instead.

`_groupByNote` was split for the same reason: `_groupRows` collects the
joined rows into `(row, labelIds, preview)` records once, and the two
shapes — `List<Note>` for the trash and the single note, `List<NoteListItem>`
for the list — are built from that. `readTableOrNull` returns null for a
table the query never joined, so the shared collector is safe on all three.

## 2026-08-15 — agent — state, cubit, card

`NotesListState.notes` is `List<NoteListItem>` and the label filter reads
`item.note.labelIds`. `NoteCard` takes the item; the `FutureBuilder`, the
`context.read<NoteService>()`, the `jsonDecode` and both the
`appflowy_editor` and `provider` imports went with it. The `Text` keeps
`maxLines: 3` — ten lines is `F054`'s, once a card can be as tall as it
needs.

## 2026-08-15 — agent — tests, checks, docs

Five tests added rather than the four the prompt named:

* `storing a document stores its preview` (VM)
* `editing a note replaces the stored preview` (VM)
* `a document that cannot be read is stored without a preview` (VM) — the
  case the reversal above created
* `the notes list carries each note's preview`, `a note nobody has opened
  has an empty preview`, `a note from another device arrives with its
  preview` (VM, over `watchNotes`)
* `a card shows its note's stored preview` (widget) — nothing else asserted
  that the card renders `item.preview` at all

The first two go through `NoteService.recordTransaction` rather than
`DocumentRepository` directly, because that is the boundary
`note_document_test.dart` drives and it reaches `store` either way.

`notes_list_screen_test.dart` needed no construction changes: it drives the
real screen, so the items come out of the query. The `watchNotes` call
sites in `note_service_test.dart` and `live_backend_sync_test.dart` did —
`n.id` became `i.note.id`.

`tool/golden_path_check.py`'s `check_document` now reads `preview` beside
`content_json` and asserts it carries the body text, per the standing rule
in `frontend/CLAUDE.md` that a schema change updates that check in the same
pass. It is the only thing that would catch an empty preview on a real
device, and the symptom there is a list of blank cards with nothing else
looking wrong.

Checks run from `frontend/`:

* `fvm dart run build_runner build --delete-conflicting-outputs` — ok
* `fvm dart format .` — 243 files, 0 changed on the final run
* `fvm flutter analyze` — No issues found
* `fvm flutter test` — 901 passed

Docs: `frontend/doc/architecture/persistence.md` gained a paragraph on the
column being derived and local, and `editor.md` now says what the list
reads instead of claiming it never crosses to the document side at all.

Next: `50-result.md`, then status `in-progress → review`.

## 2026-08-15 — agent — a formatter run from the wrong directory

One `fvm dart format .` was run from the repo root instead of `frontend/`.
Outside the package it does not see the package's language version, so it
reformatted 138 files into the pre-3.7 style — a diff the size of the client
that had nothing to do with this task. Re-running it from `frontend/` undid
all of it; `git status` is back to the 17 changed files and 3 new ones this
task actually touches, and the analyze and test runs above were repeated
afterwards on the restored tree.

Worth remembering: `fvm dart format` is only correct from inside
`frontend/`, the same rule `frontend/CLAUDE.md` states for every other `fvm`
command.
