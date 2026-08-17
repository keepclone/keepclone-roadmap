# Give the trash what its card renders

# Abstract

Every trashed note's card reads and parses its own document while it builds

# Context

`F053` took this defect out of the notes list and left it in the trash,
deliberately and on the record. `TrashedNoteCard` still fires a
`FutureBuilder` in `build()` (`trashed_note_card.dart:56`): it reaches for
`NoteService` through the context, loads that note's document JSON,
`jsonDecode`s it, builds an AppFlowy `Document` and walks the tree for a
preview. One SQLite read and one document parse per card, per build.

Nothing about that is hard to fix any more. The preview is already stored:
`DocumentRepository.store` writes `documents.preview` for every document
this device has, whether the edit was made here or arrived from a sibling,
and a trashed note's document is one of them. `watchTrash` runs through the
same query builder `watchNotes` does. What is missing is the join, and the
trash's side of it carrying the read model that comes with it.

**It got slightly worse, not better.** `F053` raised
`documentPlainTextPreview`'s default `maxLength` from 100 to 3000 so the
stored preview could fill a card's ten lines. The trash card calls that
function with its default and renders three lines, so it now builds a
string up to thirty times longer than the one it shows — per card, per
build.

Left alone, the two screens also disagree about how a card gets its text,
which is the kind of split that reads as a decision when it is only a
deferral.

# Goal

The trash query returns everything its card renders, so a trashed note's
card builds synchronously from one value and nothing in the trash path
parses a document.

# Acceptance Criteria

- `watchTrash` emits `List<NoteListItem>`, the way `watchNotes` does, and the
  trash cubit and state hold that.
- `TrashedNoteCard` takes that value. It no longer reads `NoteService` from
  the context, holds no `FutureBuilder`, and imports nothing from
  `appflowy_editor`.
- The preview is read from `documents.preview`, never computed for display.
- A trashed note nobody ever opened has no document row and renders an empty
  preview, exactly as today.
- Nothing about the trash's behaviour changes: the ordering, the
  purge-requested exclusion, restore, delete-forever and the empty state are
  untouched.
- Covered by a VM test that `watchTrash` emits the preview, and one that a
  note with no document emits an empty one.

## Not in scope: the trash's layout

The trash grid keeps its own `mainAxisExtent: 220`
(`trash_screen.dart:120-126`) and its own card shape. `F050` recorded that
deferral separately and for its own reasons — the trash has the cosmetic
half of the overflow problem and none of the bug — and `F054` decides what a
card's geometry becomes. Whether the trash ever gets a masonry is a
question for after that, not part of this task.

# Evidence

- `frontend/lib/notes/presentation/trash/widgets/trashed_note_card.dart:56`
  — the `FutureBuilder`; `:90-95` — the `documentPlainTextPreview` call that
  now defaults to a 3000-character bound
- `frontend/lib/notes/presentation/trash/trash_cubit.dart:48-52` — the
  `List<Note>` the cubit subscribes to and emits
- `frontend/lib/notes/data/note_repository.dart` — `watchTrash`, and
  `_withLabelsAndPreview` and `_groupRows` beside it, which are what
  `watchNotes` was given for this
- `frontend/lib/notes/data/documents_table.dart` — the `preview` column,
  written for every document
- `doc/roadmap/tasks/F053-what-a-card-renders/50-result.md` — the follow-up
  this task comes from, and the reasoning for leaving it out at the time
- `frontend/doc/architecture/persistence.md`, `editor.md` — what the notes
  list now does, and what the trash does not

# Settled: the trash reuses `NoteListItem`

Decided with the user on 2026-08-16, during preparation.

The objection this task was created with has expired. It expected `F054` to
hang derived geometry off `NoteListItem`, which would have left a shared type
carrying fields meaningless in the trash. `F054` did not: the read model is
still `{note, preview}`, and every derived height lives in `NoteCardGeometry`
and `NoteCardMetrics` under `presentation/notes_list/layout/`, keyed by the
item as a value. Geometry is the list's, and it stayed there.

What is left is one concept — a note, and the text its card draws beside it —
which under this repo's naming rule keeps one name. A second value of
identical shape would be two names for it, plus a second grouping path to
keep in step with the first.

`NoteListItem` therefore widens to what a *card* renders, on either screen,
and its doc comment says so. Renaming it to something screen-neutral was
considered and rejected for this task: it would touch ten library files, the
generated part, the tests and three architecture docs, none of which is what
T020 is for. If the trash ever needs a field the list has no use for,
splitting a freezed value is a mechanical change at that point.

## What widening it does not settle

The *shape* of the read model is settled here; the *form* of what it carries
is not. `preview` is plain text because that is what `F053` stored, and that
was a decision about deriving it once on write rather than per card per
build — not a decision about what a card shows.

The end state, named by the user on 2026-08-16, is a card that renders the
note's own formatting: the same relative styling the editor gives it — bold,
italic, underline, headings, and the line breaks a return makes — at the
card's own size rather than the editor's, truncated to ten lines on the
notes list and three here. Plain text is a deferral of that, not an answer
to it.

None of it is this task's work, and reusing one read model is exactly what
makes it cheap when it comes: `preview` changes type in one place and both
cards follow, instead of two values of the same shape drifting apart. What
this task owes it is one sentence in `NoteListItem`'s doc comment saying the
plain text is a deferral, so that the next reader does not take it for a
settled answer — the same mistake this task was created to stop the two
screens from making about the `FutureBuilder`.
